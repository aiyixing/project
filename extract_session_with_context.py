#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
提取SessionID及其周围的所有上下文信息
"""

import os
import re
import json
from datetime import datetime

# 主要的Session Storage目录
SESSION_STORAGE_PATH = r"C:\Users\ai88\AppData\Roaming\Trae CN\Session Storage"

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

def extract_full_context(text, source_file):
    """从文本中提取SessionID及其完整上下文"""
    results = []
    
    # 模式1: 完整的JSON对象，包含sessionId
    # 匹配包含sessionId的完整JSON对象
    json_pattern = r'\{[^{}]*"sessionId"[^{}]*\}'
    json_matches = re.findall(json_pattern, text)
    
    for json_str in json_matches:
        try:
            # 尝试解析JSON
            data = json.loads(json_str)
            
            # 检查是否包含sessionId
            if 'sessionId' in data:
                result = {
                    'raw_json': json_str,
                    'parsed_data': data,
                    'session_id': data.get('sessionId'),
                    'timestamp': data.get('timestamp'),
                    'datetime': None,
                    'source': source_file,
                    'context_type': 'full_json'
                }
                
                # 转换时间戳
                if 'timestamp' in data:
                    try:
                        ts = data['timestamp']
                        if isinstance(ts, (int, float)):
                            if ts > 1e12:
                                dt = datetime.fromtimestamp(ts / 1000)
                            else:
                                dt = datetime.fromtimestamp(ts)
                            result['datetime'] = dt.strftime('%Y-%m-%d %H:%M:%S')
                    except:
                        pass
                
                results.append(result)
        except json.JSONDecodeError:
            # JSON解析失败，尝试手动提取
            session_id_match = re.search(r'"sessionId"\s*:\s*"([^"]+)"', json_str)
            timestamp_match = re.search(r'"timestamp"\s*:\s*(\d+)', json_str)
            
            if session_id_match:
                result = {
                    'raw_json': json_str,
                    'parsed_data': None,
                    'session_id': session_id_match.group(1),
                    'timestamp': timestamp_match.group(1) if timestamp_match else None,
                    'datetime': None,
                    'source': source_file,
                    'context_type': 'partial_json'
                }
                
                if timestamp_match:
                    try:
                        ts = int(timestamp_match.group(1))
                        if ts > 1e12:
                            dt = datetime.fromtimestamp(ts / 1000)
                        else:
                            dt = datetime.fromtimestamp(ts)
                        result['datetime'] = dt.strftime('%Y-%m-%d %H:%M:%S')
                    except:
                        pass
                
                results.append(result)
    
    # 模式2: 查找__tea_session_id相关的内容
    tea_pattern = r'__tea_session_id[^}]*\{[^}]*\}'
    tea_matches = re.findall(tea_pattern, text)
    
    for match in tea_matches:
        session_id_match = re.search(r'"sessionId"\s*:\s*"([^"]+)"', match)
        timestamp_match = re.search(r'"timestamp"\s*:\s*(\d+)', match)
        
        if session_id_match:
            result = {
                'raw_json': match,
                'parsed_data': None,
                'session_id': session_id_match.group(1),
                'timestamp': timestamp_match.group(1) if timestamp_match else None,
                'datetime': None,
                'source': source_file,
                'context_type': 'tea_session_context'
            }
            
            if timestamp_match:
                try:
                    ts = int(timestamp_match.group(1))
                    if ts > 1e12:
                        dt = datetime.fromtimestamp(ts / 1000)
                    else:
                        dt = datetime.fromtimestamp(ts)
                    result['datetime'] = dt.strftime('%Y-%m-%d %H:%M:%S')
                except:
                    pass
            
            results.append(result)
    
    # 模式3: 查找SessionID周围的上下文（前后200字符）
    uuid_pattern = r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'
    
    # 找到所有UUID的位置
    for match in re.finditer(uuid_pattern, text, re.IGNORECASE):
        session_id = match.group(0).lower()
        
        # 检查是否已经在JSON结果中
        already_found = any(r['session_id'].lower() == session_id for r in results)
        if already_found:
            continue
        
        # 提取上下文
        start = max(0, match.start() - 200)
        end = min(len(text), match.end() + 200)
        context = text[start:end]
        
        # 清理上下文
        context_clean = ''.join(c if c.isprintable() or c in '\n\r\t' else ' ' for c in context)
        
        result = {
            'raw_json': None,
            'parsed_data': None,
            'session_id': session_id,
            'timestamp': None,
            'datetime': '未知',
            'source': source_file,
            'context_type': 'uuid_with_context',
            'context': context_clean
        }
        
        results.append(result)
    
    return results

def analyze_latest_log_file():
    """分析最新的.log文件"""
    print("=" * 80)
    print("TRAE SessionID 完整上下文提取工具")
    print("=" * 80)
    print(f"当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # 查找Session Storage目录中的文件
    if not os.path.exists(SESSION_STORAGE_PATH):
        print(f"错误: 目录不存在: {SESSION_STORAGE_PATH}")
        return None
    
    files = os.listdir(SESSION_STORAGE_PATH)
    log_files = [f for f in files if f.endswith('.log')]
    
    if not log_files:
        print("没有找到.log文件")
        return None
    
    # 按修改时间排序
    log_files_with_time = []
    for f in log_files:
        file_path = os.path.join(SESSION_STORAGE_PATH, f)
        try:
            mtime = os.path.getmtime(file_path)
            size = os.path.getsize(file_path)
            log_files_with_time.append({
                'name': f,
                'path': file_path,
                'mtime': mtime,
                'datetime': datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M:%S'),
                'size': size
            })
        except:
            pass
    
    # 按时间排序
    log_files_with_time.sort(key=lambda x: x['mtime'], reverse=True)
    
    print(f"找到 {len(log_files_with_time)} 个.log文件")
    print("\n最新的文件:")
    for i, f in enumerate(log_files_with_time[:3], 1):
        print(f"  {i}. {f['name']} - {f['datetime']} - {f['size']} 字节")
    
    # 分析最新的文件
    latest = log_files_with_time[0]
    print(f"\n{'='*80}")
    print(f"分析最新文件: {latest['name']}")
    print(f"{'='*80}")
    print(f"文件路径: {latest['path']}")
    print(f"修改时间: {latest['datetime']}")
    print(f"文件大小: {latest['size']} 字节")
    
    # 读取文件内容
    try:
        with open(latest['path'], 'rb') as f:
            content = f.read()
        
        print(f"\n读取了 {len(content)} 字节")
        
        # 尝试解码
        decoded_results = try_decode_content(content)
        
        if not decoded_results:
            print("无法解码文件内容")
            return None
        
        all_results = []
        
        for encoding, text in decoded_results:
            print(f"\n--- 使用编码: {encoding} ---")
            print(f"文本长度: {len(text)} 字符")
            
            # 提取完整上下文
            results = extract_full_context(text, latest['path'])
            
            if results:
                print(f"找到 {len(results)} 个SessionID相关记录")
                all_results.extend(results)
            else:
                print("未找到SessionID相关记录")
        
        if not all_results:
            print("\n没有找到任何SessionID记录")
            return None
        
        # 去重
        unique_results = {}
        for r in all_results:
            sid = r['session_id'].lower()
            if sid not in unique_results:
                unique_results[sid] = r
            else:
                # 保留有时间戳的版本
                if unique_results[sid]['timestamp'] is None and r['timestamp'] is not None:
                    unique_results[sid] = r
        
        results_list = list(unique_results.values())
        
        # 按时间排序
        # 分离有时间戳和没有时间戳的
        with_timestamp = [r for r in results_list if r['timestamp'] is not None]
        without_timestamp = [r for r in results_list if r['timestamp'] is None]
        
        # 排序
        with_timestamp.sort(key=lambda x: x['timestamp'], reverse=True)
        without_timestamp.sort(key=lambda x: x['session_id'])
        
        sorted_results = with_timestamp + without_timestamp
        
        print(f"\n{'='*80}")
        print(f"汇总结果")
        print(f"{'='*80}")
        print(f"总记录数: {len(all_results)}")
        print(f"唯一SessionID数: {len(unique_results)}")
        print(f"带时间戳的SessionID数: {len(with_timestamp)}")
        print(f"不带时间戳的SessionID数: {len(without_timestamp)}")
        
        # 显示最新的SessionID详细信息
        if with_timestamp:
            print(f"\n{'='*80}")
            print(f"最新的5个SessionID (带时间戳) - 完整上下文")
            print(f"{'='*80}")
            
            for i, r in enumerate(with_timestamp[:5], 1):
                print(f"\n{'='*60}")
                print(f"[{i}] SessionID: {r['session_id']}")
                print(f"{'='*60}")
                print(f"  时间戳: {r['timestamp']}")
                print(f"  转换时间: {r['datetime']}")
                print(f"  来源文件: {r['source']}")
                print(f"  上下文类型: {r['context_type']}")
                
                if r['raw_json']:
                    print(f"\n  原始JSON:")
                    print(f"  {r['raw_json']}")
                
                if r['parsed_data']:
                    print(f"\n  解析后的数据:")
                    for key, value in r['parsed_data'].items():
                        print(f"    {key}: {value}")
                
                if 'context' in r and r['context']:
                    print(f"\n  周围上下文:")
                    print(f"  {r['context'][:500]}")
                    if len(r['context']) > 500:
                        print(f"  ... (上下文被截断，共{len(r['context'])}字符)")
                
                # 计算时间差
                try:
                    if r['timestamp']:
                        ts = r['timestamp']
                        if isinstance(ts, str):
                            ts = int(ts)
                        if ts > 1e12:
                            ts_seconds = ts / 1000
                        else:
                            ts_seconds = ts
                        
                        session_time = datetime.fromtimestamp(ts_seconds)
                        current_time = datetime.now()
                        time_diff = current_time - session_time
                        
                        print(f"\n  时间差分析:")
                        print(f"    当前时间: {current_time.strftime('%Y-%m-%d %H:%M:%S')}")
                        print(f"    Session时间: {session_time.strftime('%Y-%m-%d %H:%M:%S')}")
                        print(f"    时间差: {time_diff}")
                        print(f"    约 {time_diff.total_seconds()/60:.1f} 分钟前")
                except Exception as e:
                    print(f"  计算时间差时出错: {e}")
            
            # 显示最新的那个的详细信息
            latest_session = with_timestamp[0]
            print(f"\n{'='*80}")
            print(f"最新的SessionID详细信息")
            print(f"{'='*80}")
            print(f"\nSessionID: {latest_session['session_id']}")
            print(f"时间戳: {latest_session['timestamp']}")
            print(f"转换时间: {latest_session['datetime']}")
            print(f"来源文件: {latest_session['source']}")
            print(f"上下文类型: {latest_session['context_type']}")
            
            if latest_session['raw_json']:
                print(f"\n原始JSON内容:")
                print("-" * 60)
                print(latest_session['raw_json'])
                print("-" * 60)
            
            if latest_session['parsed_data']:
                print(f"\n解析后的完整数据:")
                print("-" * 60)
                for key, value in latest_session['parsed_data'].items():
                    print(f"  {key}: {value}")
                print("-" * 60)
        
        # 保存结果
        output_file = os.path.join(os.getcwd(), 'session_full_context.json')
        try:
            output_data = {
                'extract_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'source_file': latest['path'],
                'source_file_mtime': latest['datetime'],
                'total_records': len(all_results),
                'unique_sessions': len(unique_results),
                'sessions': sorted_results[:100]  # 只保存前100个
            }
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, indent=2, ensure_ascii=False)
            
            print(f"\n结果已保存到: {output_file}")
            
            # 同时保存文本格式
            text_file = os.path.join(os.getcwd(), 'session_full_context.txt')
            with open(text_file, 'w', encoding='utf-8') as f:
                f.write("=" * 80 + "\n")
                f.write("TRAE SessionID 完整上下文提取报告\n")
                f.write("=" * 80 + "\n")
                f.write(f"提取时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"来源文件: {latest['path']}\n")
                f.write(f"文件修改时间: {latest['datetime']}\n")
                f.write(f"总记录数: {len(all_results)}\n")
                f.write(f"唯一SessionID数: {len(unique_results)}\n")
                
                if with_timestamp:
                    f.write("\n" + "=" * 80 + "\n")
                    f.write("最新的SessionID (带时间戳)\n")
                    f.write("=" * 80 + "\n")
                    
                    for i, r in enumerate(with_timestamp[:10], 1):
                        f.write(f"\n[{i}] SessionID: {r['session_id']}\n")
                        f.write(f"    时间: {r['datetime']}\n")
                        f.write(f"    时间戳: {r['timestamp']}\n")
                        f.write(f"    上下文类型: {r['context_type']}\n")
                        if r['raw_json']:
                            f.write(f"    原始JSON: {r['raw_json']}\n")
                        if r['parsed_data']:
                            f.write(f"    解析数据: {json.dumps(r['parsed_data'], ensure_ascii=False)}\n")
            
            print(f"文本格式已保存到: {text_file}")
            
        except Exception as e:
            print(f"保存结果时出错: {e}")
            import traceback
            traceback.print_exc()
        
        return with_timestamp[0] if with_timestamp else (sorted_results[0] if sorted_results else None)
        
    except Exception as e:
        print(f"分析文件时出错: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    main_result = analyze_latest_log_file()
    
    if main_result:
        print(f"\n{'='*80}")
        print(f"最终结果")
        print(f"{'='*80}")
        print(f"SessionID: {main_result['session_id']}")
        print(f"时间: {main_result['datetime']}")
        print(f"来源: {main_result['source']}")
