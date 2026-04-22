#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
脚本用于提取和分析TRAE的Session Storage中的SessionID
"""

import os
import re
import json
from datetime import datetime

# Session Storage目录路径
SESSION_STORAGE_PATH = r"C:\Users\ai88\AppData\Roaming\Trae CN\Session Storage"

def extract_session_ids_from_log_file(log_file_path):
    """从.log文件中提取SessionID"""
    print(f"\n{'='*80}")
    print(f"从文件提取SessionID: {os.path.basename(log_file_path)}")
    print(f"{'='*80}")
    
    session_ids = []
    
    try:
        with open(log_file_path, 'rb') as f:
            content = f.read()
        
        print(f"文件大小: {len(content)} 字节")
        print(f"修改时间: {datetime.fromtimestamp(os.path.getmtime(log_file_path))}")
        
        # 方法1: 尝试解码为文本并使用正则表达式提取
        try:
            text_content = content.decode('utf-8', errors='replace')
            
            # 正则表达式匹配SessionID的JSON格式
            # 匹配类似 {"sessionId":"xxx","timestamp":123} 的格式
            json_pattern = r'\{"sessionId"\s*:\s*"([^"]+)"\s*,\s*"timestamp"\s*:\s*(\d+)\}'
            matches = re.findall(json_pattern, text_content)
            
            if matches:
                print(f"\n使用JSON模式找到 {len(matches)} 个SessionID:")
                for session_id, timestamp in matches:
                    # 转换时间戳
                    try:
                        ts = int(timestamp)
                        # 检查是毫秒还是秒
                        if ts > 1e12:  # 毫秒
                            dt = datetime.fromtimestamp(ts / 1000)
                        else:  # 秒
                            dt = datetime.fromtimestamp(ts)
                        dt_str = dt.strftime('%Y-%m-%d %H:%M:%S')
                    except:
                        dt_str = f"原始时间戳: {timestamp}"
                    
                    session_ids.append({
                        'session_id': session_id,
                        'timestamp': timestamp,
                        'datetime': dt_str,
                        'source': os.path.basename(log_file_path)
                    })
                    
                    print(f"  SessionID: {session_id}")
                    print(f"  时间: {dt_str}")
                    print()
        except Exception as e:
            print(f"文本解码方法失败: {e}")
        
        # 方法2: 直接在二进制内容中搜索UUID格式的SessionID
        # UUID格式: 8-4-4-4-12 个十六进制字符
        uuid_pattern = rb'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}'
        uuid_matches = re.findall(uuid_pattern, content)
        
        if uuid_matches:
            print(f"\n使用UUID模式找到 {len(uuid_matches)} 个可能的SessionID:")
            unique_uuids = list(set([m.decode('utf-8') for m in uuid_matches]))
            print(f"其中唯一的UUID数量: {len(unique_uuids)}")
            
            for i, uuid in enumerate(unique_uuids, 1):
                # 检查是否已经在session_ids中
                exists = any(s['session_id'] == uuid for s in session_ids)
                if not exists:
                    session_ids.append({
                        'session_id': uuid,
                        'timestamp': None,
                        'datetime': '未知',
                        'source': os.path.basename(log_file_path)
                    })
                print(f"  {i}. {uuid} {'(已在JSON中找到)' if exists else ''}")
        
        # 方法3: 搜索特定的键值对模式
        # 搜索 "sessionId" 或 "__tea_session_id" 附近的内容
        search_patterns = [
            rb'sessionId',
            rb'__tea_session_id',
            rb'SessionID',
            rb'session_id'
        ]
        
        print(f"\n搜索特定模式的上下文:")
        for pattern in search_patterns:
            positions = []
            start = 0
            while True:
                pos = content.find(pattern, start)
                if pos == -1:
                    break
                positions.append(pos)
                start = pos + 1
            
            if positions:
                print(f"\n找到 '{pattern.decode('utf-8', errors='ignore')}' 模式 {len(positions)} 次")
                for i, pos in enumerate(positions[:5], 1):  # 只显示前5个
                    # 显示匹配位置前后的内容
                    start_ctx = max(0, pos - 30)
                    end_ctx = min(len(content), pos + len(pattern) + 100)
                    ctx = content[start_ctx:end_ctx]
                    
                    # 尝试转换为可读格式
                    try:
                        ctx_text = ctx.decode('utf-8', errors='replace')
                    except:
                        ctx_text = ctx.hex()
                    
                    print(f"  匹配 {i} (位置 {pos}):")
                    print(f"    上下文: {repr(ctx_text)[:300]}")
                if len(positions) > 5:
                    print(f"  ... 还有 {len(positions) - 5} 个匹配")
        
    except Exception as e:
        print(f"读取文件失败: {e}")
        import traceback
        traceback.print_exc()
    
    return session_ids

def extract_session_ids_from_ldb_file(ldb_file_path):
    """从.ldb文件中提取SessionID"""
    print(f"\n{'='*80}")
    print(f"从文件提取SessionID: {os.path.basename(ldb_file_path)}")
    print(f"{'='*80}")
    
    session_ids = []
    
    try:
        with open(ldb_file_path, 'rb') as f:
            content = f.read()
        
        print(f"文件大小: {len(content)} 字节")
        print(f"修改时间: {datetime.fromtimestamp(os.path.getmtime(ldb_file_path))}")
        
        # 在二进制内容中搜索UUID格式的SessionID
        uuid_pattern = rb'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}'
        uuid_matches = re.findall(uuid_pattern, content)
        
        if uuid_matches:
            print(f"\n找到 {len(uuid_matches)} 个UUID格式的SessionID:")
            unique_uuids = list(set([m.decode('utf-8') for m in uuid_matches]))
            print(f"其中唯一的UUID数量: {len(unique_uuids)}")
            
            for i, uuid in enumerate(unique_uuids, 1):
                session_ids.append({
                    'session_id': uuid,
                    'timestamp': None,
                    'datetime': '未知',
                    'source': os.path.basename(ldb_file_path)
                })
                print(f"  {i}. {uuid}")
        
        # 搜索JSON格式的SessionID
        try:
            text_content = content.decode('utf-8', errors='replace')
            json_pattern = r'\{"sessionId"\s*:\s*"([^"]+)"\s*,\s*"timestamp"\s*:\s*(\d+)\}'
            matches = re.findall(json_pattern, text_content)
            
            if matches:
                print(f"\n找到 {len(matches)} 个JSON格式的SessionID:")
                for session_id, timestamp in matches:
                    try:
                        ts = int(timestamp)
                        if ts > 1e12:
                            dt = datetime.fromtimestamp(ts / 1000)
                        else:
                            dt = datetime.fromtimestamp(ts)
                        dt_str = dt.strftime('%Y-%m-%d %H:%M:%S')
                    except:
                        dt_str = f"原始时间戳: {timestamp}"
                    
                    # 检查是否已经存在
                    exists = any(s['session_id'] == session_id for s in session_ids)
                    if not exists:
                        session_ids.append({
                            'session_id': session_id,
                            'timestamp': timestamp,
                            'datetime': dt_str,
                            'source': os.path.basename(ldb_file_path)
                        })
                    
                    print(f"  SessionID: {session_id}")
                    print(f"  时间: {dt_str}")
                    print()
        except Exception as e:
            print(f"JSON模式搜索失败: {e}")
        
    except Exception as e:
        print(f"读取文件失败: {e}")
        import traceback
        traceback.print_exc()
    
    return session_ids

def analyze_all_session_ids(all_session_ids):
    """分析所有收集到的SessionID"""
    print(f"\n{'='*80}")
    print("所有SessionID分析报告")
    print(f"{'='*80}")
    
    if not all_session_ids:
        print("没有找到任何SessionID")
        return
    
    # 去重
    unique_sessions = {}
    for session in all_session_ids:
        sid = session['session_id']
        if sid not in unique_sessions:
            unique_sessions[sid] = session
        else:
            # 如果已有记录但没有时间戳，更新为有时间戳的
            if unique_sessions[sid]['timestamp'] is None and session['timestamp'] is not None:
                unique_sessions[sid] = session
    
    print(f"总共找到 {len(all_session_ids)} 个SessionID记录")
    print(f"其中唯一的SessionID数量: {len(unique_sessions)}")
    print()
    
    # 按时间排序（如果有时间戳）
    sorted_sessions = sorted(
        unique_sessions.values(),
        key=lambda x: x['timestamp'] if x['timestamp'] is not None else '0',
        reverse=True
    )
    
    print("按时间排序的唯一SessionID:")
    print("-" * 100)
    print(f"{'序号':<4} {'SessionID':<40} {'时间':<25} {'来源':<20}")
    print("-" * 100)
    
    for i, session in enumerate(sorted_sessions, 1):
        print(f"{i:<4} {session['session_id']:<40} {session['datetime']:<25} {session['source']:<20}")
    
    print("-" * 100)
    
    # 统计各来源的SessionID数量
    print("\n各文件来源统计:")
    source_counts = {}
    for session in all_session_ids:
        source = session['source']
        if source not in source_counts:
            source_counts[source] = 0
        source_counts[source] += 1
    
    for source, count in source_counts.items():
        print(f"  {source}: {count} 个")
    
    # 最新的几个SessionID
    print("\n最新的5个SessionID（按时间戳）:")
    recent_sessions = [s for s in sorted_sessions if s['timestamp'] is not None][:5]
    for i, session in enumerate(recent_sessions, 1):
        print(f"  {i}. {session['session_id']}")
        print(f"     时间: {session['datetime']}")
        print(f"     来源: {session['source']}")
    
    return unique_sessions

def save_session_ids_to_file(unique_sessions, output_file):
    """将SessionID保存到文件"""
    print(f"\n{'='*80}")
    print(f"保存SessionID到文件: {output_file}")
    print(f"{'='*80}")
    
    try:
        # 准备数据
        output_data = {
            'extract_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'total_unique_sessions': len(unique_sessions),
            'sessions': list(unique_sessions.values())
        }
        
        # 保存为JSON
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        
        print(f"成功保存 {len(unique_sessions)} 个唯一SessionID到 {output_file}")
        
        # 同时保存为文本文件，方便查看
        text_file = output_file.replace('.json', '.txt')
        with open(text_file, 'w', encoding='utf-8') as f:
            f.write(f"TRAE SessionID 提取报告\n")
            f.write(f"提取时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"唯一SessionID数量: {len(unique_sessions)}\n")
            f.write(f"\n{'='*80}\n")
            f.write(f"所有SessionID列表:\n")
            f.write(f"{'='*80}\n\n")
            
            # 按时间排序
            sorted_sessions = sorted(
                unique_sessions.values(),
                key=lambda x: x['timestamp'] if x['timestamp'] is not None else '0',
                reverse=True
            )
            
            for i, session in enumerate(sorted_sessions, 1):
                f.write(f"[{i}] SessionID: {session['session_id']}\n")
                f.write(f"    时间: {session['datetime']}\n")
                f.write(f"    来源: {session['source']}\n")
                f.write("\n")
        
        print(f"同时保存文本格式到: {text_file}")
        
    except Exception as e:
        print(f"保存文件失败: {e}")
        import traceback
        traceback.print_exc()

def main():
    """主函数"""
    print("=" * 80)
    print("TRAE SessionID 提取和分析工具")
    print("=" * 80)
    print(f"运行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    all_session_ids = []
    
    # 检查Session Storage目录
    if not os.path.exists(SESSION_STORAGE_PATH):
        print(f"错误: Session Storage目录不存在: {SESSION_STORAGE_PATH}")
        return
    
    # 获取所有文件
    files = os.listdir(SESSION_STORAGE_PATH)
    
    # 处理.log文件
    log_files = [f for f in files if f.endswith('.log')]
    for log_file in sorted(log_files):
        log_path = os.path.join(SESSION_STORAGE_PATH, log_file)
        session_ids = extract_session_ids_from_log_file(log_path)
        all_session_ids.extend(session_ids)
    
    # 处理.ldb文件
    ldb_files = [f for f in files if f.endswith('.ldb')]
    for ldb_file in sorted(ldb_files):
        ldb_path = os.path.join(SESSION_STORAGE_PATH, ldb_file)
        session_ids = extract_session_ids_from_ldb_file(ldb_path)
        all_session_ids.extend(session_ids)
    
    # 分析所有SessionID
    unique_sessions = analyze_all_session_ids(all_session_ids)
    
    # 保存到文件
    if unique_sessions:
        output_file = os.path.join(os.getcwd(), 'trae_session_ids.json')
        save_session_ids_to_file(unique_sessions, output_file)
        
        # 显示最新的SessionID
        print(f"\n{'='*80}")
        print("当前最新的SessionID（可能是当前会话）:")
        print(f"{'='*80}")
        
        # 按时间戳排序，取最新的
        sorted_by_time = sorted(
            unique_sessions.values(),
            key=lambda x: x['timestamp'] if x['timestamp'] is not None else '0',
            reverse=True
        )
        
        if sorted_by_time:
            latest = sorted_by_time[0]
            print(f"\nSessionID: {latest['session_id']}")
            print(f"时间: {latest['datetime']}")
            print(f"来源: {latest['source']}")
            
            # 同时显示最近的几个
            if len(sorted_by_time) > 1:
                print(f"\n最近的 {min(5, len(sorted_by_time))} 个SessionID:")
                for i, s in enumerate(sorted_by_time[:5], 1):
                    marker = " [最新]" if i == 1 else ""
                    print(f"  {i}. {s['session_id']}{marker} ({s['datetime']})")
    
    print("\n" + "=" * 80)
    print("分析完成")
    print("=" * 80)
    
    return unique_sessions

if __name__ == "__main__":
    main()
