#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
搜索TRAE所有包含LDB文件的目录，找到最新的SessionID
"""

import os
import re
import json
from datetime import datetime

# TRAE相关的所有可能包含LevelDB的目录
TRAE_ROAMING_PATH = r"C:\Users\ai88\AppData\Roaming\Trae CN"
TRAE_LOCAL_PATH = r"C:\Users\ai88\AppData\Local\Trae CN"

# 要搜索的目录列表
SEARCH_DIRS = [
    # Session Storage目录
    os.path.join(TRAE_ROAMING_PATH, "Session Storage"),
    os.path.join(TRAE_ROAMING_PATH, "Partitions", "trae-webview", "Session Storage"),
    
    # Local Storage目录
    os.path.join(TRAE_ROAMING_PATH, "Local Storage", "leveldb"),
    os.path.join(TRAE_ROAMING_PATH, "Partitions", "trae-webview", "Local Storage", "leveldb"),
    
    # 其他可能的数据库目录
    os.path.join(TRAE_ROAMING_PATH, "Service Worker", "Database"),
    os.path.join(TRAE_ROAMING_PATH, "shared_proto_db"),
    os.path.join(TRAE_ROAMING_PATH, "Partitions", "trae-webview", "shared_proto_db"),
    
    # IndexedDB目录
    os.path.join(TRAE_ROAMING_PATH, "IndexedDB"),
    os.path.join(TRAE_ROAMING_PATH, "Partitions", "trae-webview", "IndexedDB"),
]

def try_decode_content(content):
    """尝试多种方式解码二进制内容"""
    results = []
    
    # 方法1: UTF-16 LE (最可能的编码)
    for offset in [0, 1, 2]:
        if offset < len(content):
            try:
                text = content[offset:].decode('utf-16-le', errors='replace')
                if len(text) > 0 and any(c.isprintable() for c in text):
                    results.append(('UTF-16 LE', text))
            except:
                pass
    
    # 方法2: 移除null字节后UTF-8
    try:
        cleaned = bytes(b for b in content if b != 0)
        text = cleaned.decode('utf-8', errors='replace')
        if len(text) > 0:
            results.append(('Cleaned UTF-8', text))
    except:
        pass
    
    # 方法3: 直接UTF-8
    try:
        text = content.decode('utf-8', errors='replace')
        if len(text) > 0:
            results.append(('UTF-8', text))
    except:
        pass
    
    return results

def extract_session_ids_from_text(text, source_file):
    """从文本中提取SessionID"""
    sessions = []
    
    # 模式1: 标准JSON格式 {"sessionId":"xxx","timestamp":123}
    pattern1 = r'\{\s*"sessionId"\s*:\s*"([0-9a-fA-F-]{36})"\s*,\s*"timestamp"\s*:\s*(\d+)\s*\}'
    matches1 = re.findall(pattern1, text)
    for session_id, timestamp in matches1:
        try:
            ts = int(timestamp)
            if ts > 1e12:
                dt = datetime.fromtimestamp(ts / 1000)
            else:
                dt = datetime.fromtimestamp(ts)
            dt_str = dt.strftime('%Y-%m-%d %H:%M:%S')
        except:
            dt_str = f"原始: {timestamp}"
        
        sessions.append({
            'session_id': session_id,
            'timestamp': int(timestamp) if timestamp.isdigit() else timestamp,
            'datetime': dt_str,
            'source': source_file,
            'pattern': 'JSON format'
        })
    
    # 模式2: UUID格式 (没有时间戳)
    pattern2 = r'\b([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\b'
    matches2 = re.findall(pattern2, text, re.IGNORECASE)
    for session_id in matches2:
        session_id = session_id.lower()
        # 检查是否已存在
        exists = any(s['session_id'].lower() == session_id for s in sessions)
        if not exists:
            sessions.append({
                'session_id': session_id,
                'timestamp': None,
                'datetime': '未知',
                'source': source_file,
                'pattern': 'UUID format'
            })
    
    return sessions

def find_leveldb_files(base_path):
    """查找目录中的LevelDB文件 (.log, .ldb)"""
    ldb_files = []
    
    if not os.path.exists(base_path):
        return ldb_files
    
    for root, dirs, files in os.walk(base_path):
        for file in files:
            if file.endswith(('.log', '.ldb')):
                file_path = os.path.join(root, file)
                try:
                    mtime = os.path.getmtime(file_path)
                    size = os.path.getsize(file_path)
                    ldb_files.append({
                        'path': file_path,
                        'name': file,
                        'directory': root,
                        'mtime': mtime,
                        'datetime': datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M:%S'),
                        'size': size
                    })
                except:
                    pass
    
    # 按修改时间排序
    ldb_files.sort(key=lambda x: x['mtime'], reverse=True)
    
    return ldb_files

def analyze_file(file_info):
    """分析单个文件"""
    file_path = file_info['path']
    
    sessions = []
    
    try:
        file_size = file_info['size']
        
        # 读取文件内容
        with open(file_path, 'rb') as f:
            # 如果文件太大，只读取最后2MB
            if file_size > 2 * 1024 * 1024:
                f.seek(file_size - 2 * 1024 * 1024)
                content = f.read(2 * 1024 * 1024)
            else:
                content = f.read()
        
        # 尝试解码
        decoded_results = try_decode_content(content)
        
        if not decoded_results:
            return sessions
        
        for encoding, text in decoded_results:
            # 提取SessionID
            extracted = extract_session_ids_from_text(text, file_path)
            sessions.extend(extracted)
        
    except Exception as e:
        print(f"  分析文件时出错: {e}")
    
    return sessions

def main():
    """主函数"""
    print("=" * 80)
    print("TRAE 所有LevelDB目录搜索工具")
    print("=" * 80)
    print(f"当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    all_sessions = []
    all_files = []
    
    print("=" * 80)
    print("搜索目录列表:")
    print("=" * 80)
    for d in SEARCH_DIRS:
        if os.path.exists(d):
            print(f"  ✓ {d}")
        else:
            print(f"  ✗ {d} (不存在)")
    print()
    
    # 搜索所有目录中的LevelDB文件
    print("=" * 80)
    print("查找所有LevelDB文件 (.log, .ldb)")
    print("=" * 80)
    
    for base_dir in SEARCH_DIRS:
        if os.path.exists(base_dir):
            files = find_leveldb_files(base_dir)
            all_files.extend(files)
            print(f"\n在目录 {base_dir} 中找到 {len(files)} 个文件")
    
    # 去重
    seen_paths = set()
    unique_files = []
    for f in all_files:
        if f['path'] not in seen_paths:
            seen_paths.add(f['path'])
            unique_files.append(f)
    
    # 按时间排序
    unique_files.sort(key=lambda x: x['mtime'], reverse=True)
    
    print(f"\n{'='*80}")
    print(f"总共找到 {len(unique_files)} 个唯一的LevelDB文件")
    print(f"{'='*80}")
    
    # 显示最新的20个文件
    print("\n最新的20个文件 (按修改时间排序):")
    print("-" * 100)
    print(f"{'序号':<4} {'修改时间':<20} {'大小':<10} {'文件名':<30}")
    print("-" * 100)
    for i, f in enumerate(unique_files[:20], 1):
        print(f"{i:<4} {f['datetime']:<20} {f['size']:<10} {f['name']:<30}")
        print(f"     路径: {f['path']}")
    
    # 分析最新的文件
    print(f"\n{'='*80}")
    print("开始分析最新的30个文件...")
    print(f"{'='*80}")
    
    for i, f in enumerate(unique_files[:30], 1):
        print(f"\n[{i}/{min(30, len(unique_files))}] 分析文件: {f['name']}")
        print(f"    路径: {f['path']}")
        print(f"    修改时间: {f['datetime']}")
        print(f"    大小: {f['size']} 字节")
        
        sessions = analyze_file(f)
        
        if sessions:
            print(f"    找到 {len(sessions)} 个SessionID")
            all_sessions.extend(sessions)
        else:
            print(f"    未找到SessionID")
    
    # 汇总分析
    print(f"\n{'='*80}")
    print("汇总分析结果")
    print(f"{'='*80}")
    
    if not all_sessions:
        print("未找到任何SessionID")
        return None
    
    print(f"总共找到 {len(all_sessions)} 个SessionID记录")
    
    # 去重
    unique_sessions = {}
    for s in all_sessions:
        sid = s['session_id'].lower()
        if sid not in unique_sessions:
            unique_sessions[sid] = s
        else:
            # 如果已有记录但没有时间戳，更新为有时间戳的
            if unique_sessions[sid]['timestamp'] is None and s['timestamp'] is not None:
                unique_sessions[sid] = s
    
    print(f"其中唯一的SessionID数量: {len(unique_sessions)}")
    
    # 分离有时间戳和没有时间戳的
    with_timestamp = [s for s in unique_sessions.values() if s['timestamp'] is not None]
    without_timestamp = [s for s in unique_sessions.values() if s['timestamp'] is None]
    
    # 排序
    with_timestamp.sort(key=lambda x: x['timestamp'], reverse=True)
    without_timestamp.sort(key=lambda x: x['session_id'])
    
    sorted_sessions = with_timestamp + without_timestamp
    
    # 显示最新的SessionID
    if with_timestamp:
        print(f"\n{'='*80}")
        print("最新的10个SessionID (有时间戳)")
        print(f"{'='*80}")
        print(f"{'序号':<4} {'SessionID':<40} {'时间':<25} {'来源':<30}")
        print("-" * 120)
        
        for i, s in enumerate(with_timestamp[:10], 1):
            source_short = os.path.basename(s['source'])
            print(f"{i:<4} {s['session_id']:<40} {s['datetime']:<25} {source_short:<30}")
            print(f"     完整路径: {s['source']}")
        
        # 显示最新的SessionID详细信息
        latest = with_timestamp[0]
        print(f"\n{'='*80}")
        print("最新的SessionID详细信息")
        print(f"{'='*80}")
        print(f"\nSessionID: {latest['session_id']}")
        print(f"原始时间戳: {latest['timestamp']}")
        print(f"转换时间: {latest['datetime']}")
        print(f"来源文件: {latest['source']}")
        print(f"匹配模式: {latest['pattern']}")
        
        # 计算时间差
        try:
            ts = latest['timestamp']
            if ts > 1e12:
                ts_seconds = ts / 1000
            else:
                ts_seconds = ts
            
            session_time = datetime.fromtimestamp(ts_seconds)
            current_time = datetime.now()
            time_diff = current_time - session_time
            
            hours = time_diff.total_seconds() / 3600
            minutes = time_diff.total_seconds() / 60
            
            print(f"\n时间差分析:")
            print(f"  当前时间: {current_time.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"  Session时间: {session_time.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"  时间差: {time_diff}")
            print(f"  约 {hours:.2f} 小时前 ({minutes:.1f} 分钟前)")
            
        except Exception as e:
            print(f"  计算时间差时出错: {e}")
    else:
        print("没有找到带时间戳的SessionID")
    
    # 保存结果
    output_file = os.path.join(os.getcwd(), 'all_ldb_search_results.json')
    try:
        output_data = {
            'extract_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'total_records': len(all_sessions),
            'unique_sessions': len(unique_sessions),
            'files_analyzed': [f['path'] for f in unique_files[:30]],
            'sessions': sorted_sessions[:500]  # 只保存前500个
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        
        print(f"\n结果已保存到: {output_file}")
    except Exception as e:
        print(f"保存结果时出错: {e}")
    
    return with_timestamp[0] if with_timestamp else (sorted_sessions[0] if sorted_sessions else None)

if __name__ == "__main__":
    main()
