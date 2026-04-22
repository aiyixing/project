#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
专门提取最新SessionID的脚本 - 搜索所有可能的位置
"""

import os
import re
import json
from datetime import datetime

# TRAE相关目录
TRAE_ROAMING_PATH = r"C:\Users\ai88\AppData\Roaming\Trae CN"
TRAE_LOCAL_PATH = r"C:\Users\ai88\AppData\Local\Trae CN"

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
    
    # 方法4: Latin-1
    try:
        text = content.decode('latin-1', errors='replace')
        if len(text) > 0:
            results.append(('Latin-1', text))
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
    
    # 模式3: 查找__tea_session_id附近的内容
    pattern3 = r'__tea_session_id[^}]*"sessionId"\s*:\s*"([^"]+)"'
    matches3 = re.findall(pattern3, text)
    for session_id in matches3:
        # 检查是否是UUID格式
        if re.match(r'^[0-9a-fA-F-]{36}$', session_id):
            session_id = session_id.lower()
            exists = any(s['session_id'].lower() == session_id for s in sessions)
            if not exists:
                sessions.append({
                    'session_id': session_id,
                    'timestamp': None,
                    'datetime': '未知',
                    'source': source_file,
                    'pattern': 'TEA session ID'
                })
    
    return sessions

def find_latest_log_files(base_path, max_files=10):
    """查找最新的日志文件"""
    log_files = []
    
    for root, dirs, files in os.walk(base_path):
        for file in files:
            if file.endswith(('.log', '.ldb')):
                file_path = os.path.join(root, file)
                try:
                    mtime = os.path.getmtime(file_path)
                    size = os.path.getsize(file_path)
                    log_files.append((file_path, mtime, size))
                except:
                    pass
    
    # 按修改时间排序
    log_files.sort(key=lambda x: x[1], reverse=True)
    
    # 返回最新的N个
    return log_files[:max_files]

def analyze_file(file_path):
    """分析单个文件"""
    print(f"\n{'='*80}")
    print(f"分析文件: {file_path}")
    print(f"{'='*80}")
    
    try:
        file_size = os.path.getsize(file_path)
        mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
        print(f"文件大小: {file_size} 字节")
        print(f"修改时间: {mtime.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # 读取文件内容
        with open(file_path, 'rb') as f:
            # 如果文件太大，只读取最后1MB
            if file_size > 1024 * 1024:
                f.seek(file_size - 1024 * 1024)
                content = f.read(1024 * 1024)
                print("注意: 文件太大，只读取最后1MB")
            else:
                content = f.read()
        
        # 尝试解码
        decoded_results = try_decode_content(content)
        
        if not decoded_results:
            print("无法解码文件内容")
            return []
        
        all_sessions = []
        
        for encoding, text in decoded_results:
            print(f"\n--- 使用编码: {encoding} ---")
            print(f"文本长度: {len(text)} 字符")
            
            # 显示前300个字符预览
            if len(text) > 0:
                preview = text[:300]
                preview_clean = ''.join(c if c.isprintable() or c in '\n\r\t' else '?' for c in preview)
                print(f"内容预览 (前300字符):")
                print("-" * 60)
                print(preview_clean)
                print("-" * 60)
            
            # 提取SessionID
            sessions = extract_session_ids_from_text(text, file_path)
            
            if sessions:
                print(f"\n找到 {len(sessions)} 个SessionID:")
                for i, s in enumerate(sessions[:10], 1):
                    print(f"  {i}. {s['session_id']}")
                    if s['datetime'] != '未知':
                        print(f"     时间: {s['datetime']}")
                    print(f"     匹配模式: {s['pattern']}")
                
                if len(sessions) > 10:
                    print(f"  ... 还有 {len(sessions) - 10} 个")
                
                all_sessions.extend(sessions)
            else:
                print("未找到SessionID")
        
        return all_sessions
        
    except Exception as e:
        print(f"分析文件时出错: {e}")
        import traceback
        traceback.print_exc()
        return []

def main():
    """主函数"""
    print("=" * 80)
    print("TRAE 最新SessionID提取工具")
    print("=" * 80)
    print(f"当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    all_sessions = []
    
    # 搜索目录列表
    search_dirs = [
        os.path.join(TRAE_ROAMING_PATH, "Session Storage"),
        os.path.join(TRAE_ROAMING_PATH, "Local Storage", "leveldb"),
        os.path.join(TRAE_ROAMING_PATH, "logs"),
        os.path.join(TRAE_ROAMING_PATH, "Partitions", "trae-webview", "Session Storage"),
        os.path.join(TRAE_ROAMING_PATH, "Partitions", "trae-webview", "Local Storage", "leveldb"),
    ]
    
    print("搜索以下目录中的最新文件:")
    for d in search_dirs:
        if os.path.exists(d):
            print(f"  ✓ {d}")
        else:
            print(f"  ✗ {d} (不存在)")
    
    # 查找所有最新的日志文件
    latest_files = []
    for base_dir in search_dirs:
        if os.path.exists(base_dir):
            files = find_latest_log_files(base_dir, max_files=5)
            latest_files.extend(files)
    
    # 去重并按时间排序
    seen = set()
    unique_files = []
    for f in latest_files:
        if f[0] not in seen:
            seen.add(f[0])
            unique_files.append(f)
    
    unique_files.sort(key=lambda x: x[1], reverse=True)
    
    print(f"\n{'='*80}")
    print(f"找到 {len(unique_files)} 个最新文件，按修改时间排序:")
    print(f"{'='*80}")
    for i, (file_path, mtime, size) in enumerate(unique_files[:15], 1):
        dt = datetime.fromtimestamp(mtime)
        print(f"{i:2d}. {dt.strftime('%Y-%m-%d %H:%M:%S')} - {size:10d} 字节 - {file_path}")
    
    if len(unique_files) > 15:
        print(f"... 还有 {len(unique_files) - 15} 个文件")
    
    # 分析最新的几个文件
    print(f"\n{'='*80}")
    print("开始分析最新的文件...")
    print(f"{'='*80}")
    
    for file_path, mtime, size in unique_files[:10]:  # 只分析最新的10个
        sessions = analyze_file(file_path)
        all_sessions.extend(sessions)
    
    # 汇总分析
    print(f"\n{'='*80}")
    print("汇总分析结果")
    print(f"{'='*80}")
    
    if not all_sessions:
        print("未找到任何SessionID")
        return
    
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
    
    # 按时间排序
    sessions_list = list(unique_sessions.values())
    
    # 分离有时间戳和没有时间戳的
    with_timestamp = [s for s in sessions_list if s['timestamp'] is not None]
    without_timestamp = [s for s in sessions_list if s['timestamp'] is None]
    
    # 排序
    with_timestamp.sort(key=lambda x: x['timestamp'], reverse=True)
    without_timestamp.sort(key=lambda x: x['session_id'])
    
    sorted_sessions = with_timestamp + without_timestamp
    
    print(f"\n{'='*80}")
    print("所有唯一SessionID (按时间排序)")
    print(f"{'='*80}")
    print(f"{'序号':<4} {'SessionID':<40} {'时间':<25} {'来源文件':<30}")
    print("-" * 120)
    
    for i, s in enumerate(sorted_sessions[:30], 1):
        source_short = os.path.basename(s['source'])
        print(f"{i:<4} {s['session_id']:<40} {s['datetime']:<25} {source_short:<30}")
    
    if len(sorted_sessions) > 30:
        print(f"... 还有 {len(sorted_sessions) - 30} 个SessionID")
    
    # 显示最新的几个
    print(f"\n{'='*80}")
    print("最新的5个SessionID (有时间戳)")
    print(f"{'='*80}")
    
    for i, s in enumerate(with_timestamp[:5], 1):
        print(f"\n[{i}] SessionID: {s['session_id']}")
        print(f"    时间: {s['datetime']}")
        print(f"    来源: {s['source']}")
        print(f"    匹配模式: {s['pattern']}")
    
    # 保存结果
    output_file = os.path.join(os.getcwd(), 'latest_session_ids.json')
    try:
        output_data = {
            'extract_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'total_records': len(all_sessions),
            'unique_sessions': len(unique_sessions),
            'sessions': sorted_sessions
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        
        print(f"\n结果已保存到: {output_file}")
    except Exception as e:
        print(f"保存结果时出错: {e}")
    
    # 返回最新的SessionID
    if with_timestamp:
        latest = with_timestamp[0]
        print(f"\n{'='*80}")
        print(f"当前最新的SessionID:")
        print(f"{'='*80}")
        print(f"SessionID: {latest['session_id']}")
        print(f"时间: {latest['datetime']}")
        print(f"来源: {latest['source']}")
        return latest
    elif sorted_sessions:
        return sorted_sessions[0]
    else:
        return None

if __name__ == "__main__":
    main()
