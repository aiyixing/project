#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
改进的SessionID提取脚本 - 处理UTF-16编码
"""

import os
import re
import json
from datetime import datetime

# Session Storage目录路径
SESSION_STORAGE_PATH = r"C:\Users\ai88\AppData\Roaming\Trae CN\Session Storage"

def try_decode_content(content):
    """尝试多种方式解码二进制内容"""
    decoded_results = []
    
    # 方法1: 尝试UTF-16 LE（常见于Windows）
    try:
        # 检查是否有UTF-16的特征（大量的\x00字节在ASCII字符之间）
        # 尝试从不同的偏移量开始解码
        for offset in [0, 1, 2]:
            if offset < len(content):
                try:
                    text = content[offset:].decode('utf-16-le', errors='replace')
                    if len(text) > 0 and any(c.isprintable() for c in text):
                        decoded_results.append({
                            'method': f'UTF-16 LE (offset {offset})',
                            'content': text
                        })
                except:
                    pass
    except:
        pass
    
    # 方法2: 尝试UTF-16 BE
    try:
        for offset in [0, 1, 2]:
            if offset < len(content):
                try:
                    text = content[offset:].decode('utf-16-be', errors='replace')
                    if len(text) > 0 and any(c.isprintable() for c in text):
                        decoded_results.append({
                            'method': f'UTF-16 BE (offset {offset})',
                            'content': text
                        })
                except:
                    pass
    except:
        pass
    
    # 方法3: 尝试UTF-8
    try:
        text = content.decode('utf-8', errors='replace')
        if len(text) > 0:
            decoded_results.append({
                'method': 'UTF-8',
                'content': text
            })
    except:
        pass
    
    # 方法4: 尝试Latin-1
    try:
        text = content.decode('latin-1', errors='replace')
        if len(text) > 0:
            decoded_results.append({
                'method': 'Latin-1',
                'content': text
            })
    except:
        pass
    
    # 方法5: 手动移除null字节后尝试UTF-8
    try:
        # 移除所有null字节
        cleaned = bytes(b for b in content if b != 0)
        text = cleaned.decode('utf-8', errors='replace')
        if len(text) > 0:
            decoded_results.append({
                'method': 'Cleaned UTF-8 (removed null bytes)',
                'content': text
            })
    except:
        pass
    
    return decoded_results

def extract_session_ids_from_text(text, source_file):
    """从文本中提取SessionID"""
    session_ids = []
    
    # 正则表达式模式1: 标准JSON格式 {"sessionId":"xxx","timestamp":123}
    json_pattern1 = r'\{\s*"sessionId"\s*:\s*"([^"]+)"\s*,\s*"timestamp"\s*:\s*(\d+)\s*\}'
    matches1 = re.findall(json_pattern1, text)
    
    for session_id, timestamp in matches1:
        try:
            ts = int(timestamp)
            if ts > 1e12:
                dt = datetime.fromtimestamp(ts / 1000)
            else:
                dt = datetime.fromtimestamp(ts)
            dt_str = dt.strftime('%Y-%m-%d %H:%M:%S')
        except:
            dt_str = f"原始时间戳: {timestamp}"
        
        session_ids.append({
            'session_id': session_id,
            'timestamp': timestamp,
            'datetime': dt_str,
            'source': source_file,
            'pattern': 'JSON format 1'
        })
    
    # 正则表达式模式2: 可能有转义字符的JSON格式
    json_pattern2 = r'\{[^{}]*"sessionId"[^{}]*"([a-fA-F0-9-]{36})"[^{}]*\}'
    matches2 = re.findall(json_pattern2, text)
    
    for session_id in matches2:
        # 检查是否已经存在
        exists = any(s['session_id'] == session_id for s in session_ids)
        if not exists:
            session_ids.append({
                'session_id': session_id,
                'timestamp': None,
                'datetime': '未知',
                'source': source_file,
                'pattern': 'JSON format 2'
            })
    
    # 正则表达式模式3: UUID格式
    uuid_pattern = r'\b([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})\b'
    matches3 = re.findall(uuid_pattern, text)
    
    for session_id in matches3:
        # 检查是否已经存在
        exists = any(s['session_id'] == session_id for s in session_ids)
        if not exists:
            session_ids.append({
                'session_id': session_id,
                'timestamp': None,
                'datetime': '未知',
                'source': source_file,
                'pattern': 'UUID format'
            })
    
    # 正则表达式模式4: 查找__tea_session_id附近的内容
    tea_pattern = r'__tea_session_id[^}]*\{[^}]*"sessionId"\s*:\s*"([^"]+)"'
    matches4 = re.findall(tea_pattern, text)
    
    for session_id in matches4:
        # 检查是否已经存在
        exists = any(s['session_id'] == session_id for s in session_ids)
        if not exists:
            session_ids.append({
                'session_id': session_id,
                'timestamp': None,
                'datetime': '未知',
                'source': source_file,
                'pattern': 'TEA session ID'
            })
    
    return session_ids

def extract_session_ids_from_file(file_path):
    """从文件中提取SessionID"""
    all_session_ids = []
    
    try:
        with open(file_path, 'rb') as f:
            content = f.read()
        
        file_name = os.path.basename(file_path)
        file_size = len(content)
        mod_time = datetime.fromtimestamp(os.path.getmtime(file_path))
        
        print(f"\n{'='*80}")
        print(f"处理文件: {file_name}")
        print(f"{'='*80}")
        print(f"文件大小: {file_size} 字节")
        print(f"修改时间: {mod_time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # 尝试多种解码方式
        decoded_results = try_decode_content(content)
        
        if not decoded_results:
            print("无法解码文件内容")
            return all_session_ids
        
        print(f"\n尝试了 {len(decoded_results)} 种解码方式")
        
        for result in decoded_results:
            method = result['method']
            text = result['content']
            
            print(f"\n--- 解码方式: {method} ---")
            print(f"解码后文本长度: {len(text)} 字符")
            
            # 显示前500个字符的预览
            if len(text) > 0:
                preview = text[:500]
                # 替换不可打印字符
                preview_clean = ''.join(c if c.isprintable() or c in '\n\r\t' else '?' for c in preview)
                print(f"内容预览 (前500字符):")
                print("-" * 60)
                print(preview_clean)
                print("-" * 60)
            
            # 提取SessionID
            session_ids = extract_session_ids_from_text(text, file_name)
            
            if session_ids:
                print(f"\n使用此解码方式找到 {len(session_ids)} 个SessionID")
                all_session_ids.extend(session_ids)
                
                # 显示找到的SessionID
                for i, sid in enumerate(session_ids[:10], 1):
                    print(f"  {i}. {sid['session_id']}")
                    if sid['datetime'] != '未知':
                        print(f"     时间: {sid['datetime']}")
                    print(f"     匹配模式: {sid['pattern']}")
                
                if len(session_ids) > 10:
                    print(f"  ... 还有 {len(session_ids) - 10} 个")
        
    except Exception as e:
        print(f"处理文件时出错: {e}")
        import traceback
        traceback.print_exc()
    
    return all_session_ids

def analyze_and_save_results(all_session_ids):
    """分析并保存结果"""
    print(f"\n{'='*80}")
    print("SessionID 分析结果")
    print(f"{'='*80}")
    
    if not all_session_ids:
        print("没有找到任何SessionID")
        return None
    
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
    
    # 按时间排序
    sorted_sessions = sorted(
        unique_sessions.values(),
        key=lambda x: x['timestamp'] if x['timestamp'] is not None else '0',
        reverse=True
    )
    
    print(f"\n按时间排序的唯一SessionID (前20个):")
    print("-" * 120)
    print(f"{'序号':<4} {'SessionID':<40} {'时间':<25} {'来源':<20} {'匹配模式':<15}")
    print("-" * 120)
    
    for i, session in enumerate(sorted_sessions[:20], 1):
        print(f"{i:<4} {session['session_id']:<40} {session['datetime']:<25} {session['source']:<20} {session['pattern']:<15}")
    
    if len(sorted_sessions) > 20:
        print(f"\n... 还有 {len(sorted_sessions) - 20} 个SessionID")
    
    # 显示最新的几个
    print(f"\n{'='*80}")
    print("最新的5个SessionID (按时间戳)")
    print(f"{'='*80}")
    
    recent_sessions = [s for s in sorted_sessions if s['timestamp'] is not None][:5]
    for i, session in enumerate(recent_sessions, 1):
        print(f"\n[{i}] SessionID: {session['session_id']}")
        print(f"    时间: {session['datetime']}")
        print(f"    来源: {session['source']}")
        print(f"    匹配模式: {session['pattern']}")
    
    # 保存到文件
    output_file = os.path.join(os.getcwd(), 'trae_session_ids_v2.json')
    text_file = os.path.join(os.getcwd(), 'trae_session_ids_v2.txt')
    
    try:
        # JSON格式
        output_data = {
            'extract_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'total_records': len(all_session_ids),
            'unique_sessions': len(unique_sessions),
            'sessions': sorted_sessions
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        
        print(f"\n已保存JSON格式到: {output_file}")
        
        # 文本格式
        with open(text_file, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("TRAE SessionID 提取报告 (v2)\n")
            f.write("=" * 80 + "\n")
            f.write(f"提取时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"总记录数: {len(all_session_ids)}\n")
            f.write(f"唯一SessionID数: {len(unique_sessions)}\n")
            f.write("\n" + "=" * 80 + "\n")
            f.write("所有SessionID列表 (按时间排序)\n")
            f.write("=" * 80 + "\n\n")
            
            for i, session in enumerate(sorted_sessions, 1):
                f.write(f"[{i}] SessionID: {session['session_id']}\n")
                f.write(f"    时间: {session['datetime']}\n")
                f.write(f"    来源: {session['source']}\n")
                f.write(f"    匹配模式: {session['pattern']}\n")
                f.write("\n")
        
        print(f"已保存文本格式到: {text_file}")
        
    except Exception as e:
        print(f"保存文件时出错: {e}")
    
    # 返回最新的SessionID
    if recent_sessions:
        return recent_sessions[0]
    elif sorted_sessions:
        return sorted_sessions[0]
    else:
        return None

def main():
    """主函数"""
    print("=" * 80)
    print("TRAE SessionID 提取工具 v2")
    print("=" * 80)
    print(f"运行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    all_session_ids = []
    
    # 检查目录
    if not os.path.exists(SESSION_STORAGE_PATH):
        print(f"错误: 目录不存在: {SESSION_STORAGE_PATH}")
        return None
    
    # 获取所有文件
    files = os.listdir(SESSION_STORAGE_PATH)
    
    # 优先处理.log文件（通常包含最新数据）
    log_files = sorted([f for f in files if f.endswith('.log')], 
                        key=lambda x: os.path.getmtime(os.path.join(SESSION_STORAGE_PATH, x)),
                        reverse=True)
    
    # 然后处理.ldb文件
    ldb_files = sorted([f for f in files if f.endswith('.ldb')],
                        key=lambda x: os.path.getmtime(os.path.join(SESSION_STORAGE_PATH, x)),
                        reverse=True)
    
    print(f"找到 {len(log_files)} 个.log文件, {len(ldb_files)} 个.ldb文件")
    print()
    
    # 处理.log文件
    for log_file in log_files:
        log_path = os.path.join(SESSION_STORAGE_PATH, log_file)
        session_ids = extract_session_ids_from_file(log_path)
        all_session_ids.extend(session_ids)
    
    # 处理.ldb文件
    for ldb_file in ldb_files:
        ldb_path = os.path.join(SESSION_STORAGE_PATH, ldb_file)
        session_ids = extract_session_ids_from_file(ldb_path)
        all_session_ids.extend(session_ids)
    
    # 分析结果
    latest_session = analyze_and_save_results(all_session_ids)
    
    print(f"\n{'='*80}")
    print("处理完成")
    print(f"{'='*80}")
    
    if latest_session:
        print(f"\n当前最新的SessionID:")
        print(f"  SessionID: {latest_session['session_id']}")
        print(f"  时间: {latest_session['datetime']}")
        print(f"  来源: {latest_session['source']}")
    
    return latest_session

if __name__ == "__main__":
    main()
