#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
优化版：重点搜索最新的TRAE数据
避免处理过大的历史日志文件
"""

import os
import sqlite3
import json
import base64
import zlib
import re
from datetime import datetime
from pathlib import Path

# 重点搜索目录
KEY_DIRECTORIES = [
    r"C:\Users\ai88\AppData\Roaming\Trae CN\Session Storage",
    r"C:\Users\ai88\AppData\Roaming\Trae CN\User\workspaceStorage",
    r"C:\Users\ai88\AppData\Roaming\Trae CN\Local Storage",
]

# 已知的ID
KNOWN_IDS = {
    "user_id": "344604964828025",
    "workspace_session_id": "69e942b269e3880c0907ff64",
}

# 搜索模式
SEARCH_PATTERNS = {
    "uuid": re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', re.IGNORECASE),
    "hex_24": re.compile(r'[0-9a-f]{24}', re.IGNORECASE),
    "hex_32": re.compile(r'[0-9a-f]{32}', re.IGNORECASE),
    "custom_format": re.compile(r'\.344604964828025:[0-9a-f]{32}_[0-9a-f]{24}\.[0-9a-f]{24}\.[0-9a-f]{24}:Trae', re.IGNORECASE),
}

def decode_value(value):
    """尝试解码各种类型的值"""
    if value is None:
        return None
    
    if isinstance(value, bytes):
        for encoding in ['utf-8', 'utf-16', 'utf-16-le', 'latin-1']:
            try:
                return value.decode(encoding)
            except:
                pass
        
        try:
            decoded = base64.b64decode(value)
            for encoding in ['utf-8', 'utf-16', 'latin-1']:
                try:
                    return decoded.decode(encoding)
                except:
                    pass
        except:
            pass
        
        try:
            decompressed = zlib.decompress(value)
            for encoding in ['utf-8', 'utf-16', 'latin-1']:
                try:
                    return decompressed.decode(encoding)
                except:
                    pass
        except:
            pass
        
        try:
            return value.decode('latin-1')
        except:
            return f"<binary:{len(value)}>"
    
    return str(value)

def search_in_text(text, file_path, context=""):
    """在文本中搜索所有模式"""
    results = []
    
    for pattern_name, pattern in SEARCH_PATTERNS.items():
        matches = pattern.findall(text)
        for match in matches:
            start_idx = max(0, text.find(match) - 100)
            end_idx = min(len(text), text.find(match) + len(match) + 100)
            context_snippet = text[start_idx:end_idx].replace('\n', ' ').replace('\r', '')
            
            results.append({
                "pattern": pattern_name,
                "match": match,
                "file": str(file_path),
                "context": context,
                "snippet": context_snippet,
                "found_at": datetime.now().isoformat()
            })
    
    for id_name, id_value in KNOWN_IDS.items():
        if id_value in text:
            start_idx = max(0, text.find(id_value) - 100)
            end_idx = min(len(text), text.find(id_value) + len(id_value) + 100)
            context_snippet = text[start_idx:end_idx].replace('\n', ' ').replace('\r', '')
            
            results.append({
                "pattern": f"known_{id_name}",
                "match": id_value,
                "file": str(file_path),
                "context": context,
                "snippet": context_snippet,
                "found_at": datetime.now().isoformat()
            })
    
    return results

def analyze_sqlite_db(db_path):
    """分析SQLite数据库"""
    results = []
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
        tables = cursor.fetchall()
        
        for table in tables:
            table_name = table[0]
            
            try:
                cursor.execute(f"SELECT * FROM [{table_name}]")
                rows = cursor.fetchall()
                
                cursor.execute(f"PRAGMA table_info([{table_name}])")
                columns = [col[1] for col in cursor.fetchall()]
                
                for row_idx, row in enumerate(rows):
                    for col_idx, value in enumerate(row):
                        if value is None:
                            continue
                        
                        col_name = columns[col_idx] if col_idx < len(columns) else f"col_{col_idx}"
                        decoded = decode_value(value)
                        
                        if isinstance(decoded, str):
                            found = search_in_text(decoded, db_path, f"Table: {table_name}, Row: {row_idx}, Col: {col_name}")
                            results.extend(found)
                        
                        try:
                            if isinstance(decoded, str) and (decoded.startswith('{') or decoded.startswith('[')):
                                parsed = json.loads(decoded)
                                json_str = json.dumps(parsed, ensure_ascii=False)
                                found = search_in_text(json_str, db_path, f"Table: {table_name}, Row: {row_idx}, Col: {col_name} (JSON)")
                                results.extend(found)
                        except:
                            pass
                            
            except Exception as e:
                pass
        
        conn.close()
        
    except Exception as e:
        pass
    
    return results

def analyze_leveldb_file(file_path):
    """分析LevelDB文件"""
    results = []
    
    try:
        with open(file_path, 'rb') as f:
            content = f.read()
        
        for encoding in ['utf-8', 'utf-16', 'utf-16-le', 'latin-1']:
            try:
                decoded = content.decode(encoding)
                found = search_in_text(decoded, file_path, f"LevelDB ({encoding})")
                results.extend(found)
            except:
                pass
        
        chunk_size = 16384
        for i in range(0, len(content), chunk_size):
            chunk = content[i:i+chunk_size]
            
            for encoding in ['utf-8', 'utf-16', 'latin-1']:
                try:
                    decoded = chunk.decode(encoding, errors='ignore')
                    found = search_in_text(decoded, file_path, f"LevelDB chunk {i//chunk_size} ({encoding})")
                    results.extend(found)
                except:
                    pass
                    
    except Exception as e:
        pass
    
    return results

def get_latest_log_directory(logs_dir):
    """获取最新的日志目录"""
    if not os.path.exists(logs_dir):
        return None
    
    subdirs = [d for d in os.listdir(logs_dir) if os.path.isdir(os.path.join(logs_dir, d))]
    
    if not subdirs:
        return None
    
    subdirs.sort(reverse=True)
    return os.path.join(logs_dir, subdirs[0])

def search_key_directories():
    """搜索重点目录"""
    all_results = []
    
    for base_dir in KEY_DIRECTORIES:
        print(f"\n{'='*80}")
        print(f"搜索目录: {base_dir}")
        print(f"{'='*80}")
        
        if not os.path.exists(base_dir):
            print(f"  目录不存在")
            continue
        
        for root, dirs, files in os.walk(base_dir):
            # 跳过不需要的目录
            dirs[:] = [d for d in dirs if d not in ['node_modules', '.git', '__pycache__']]
            
            for file_name in files:
                file_path = os.path.join(root, file_name)
                ext = os.path.splitext(file_name)[1].lower()
                
                try:
                    # SQLite数据库
                    if ext in ['.db', '.sqlite', '.sqlite3', '.vscdb']:
                        print(f"  [DB] {file_path}")
                        results = analyze_sqlite_db(file_path)
                        if results:
                            print(f"        找到 {len(results)} 个匹配")
                        all_results.extend(results)
                    
                    # LevelDB文件
                    elif ext in ['.ldb', '.log']:
                        # 只处理最近修改的文件
                        try:
                            mtime = os.path.getmtime(file_path)
                            mtime_str = datetime.fromtimestamp(mtime).strftime('%Y-%m-%d')
                            # 只处理最近3天的文件
                            days_old = (datetime.now() - datetime.fromtimestamp(mtime)).days
                            if days_old <= 3:
                                print(f"  [LDB] {file_path} ({days_old}天前)")
                                results = analyze_leveldb_file(file_path)
                                if results:
                                    print(f"        找到 {len(results)} 个匹配")
                                all_results.extend(results)
                        except:
                            pass
                            
                except Exception as e:
                    print(f"  [ERROR] {file_path}: {e}")
    
    return all_results

def deduplicate_results(results):
    """对结果去重"""
    seen = set()
    unique = []
    
    for result in results:
        key = (result.get('match', ''), result.get('file', ''), result.get('pattern', ''))
        
        if key not in seen:
            seen.add(key)
            unique.append(result)
    
    return unique

def analyze_custom_format(results):
    """分析自定义格式的Session ID"""
    custom_results = [r for r in results if r.get('pattern') == 'custom_format']
    
    if not custom_results:
        print("\n【警告】未找到完整的自定义格式Session ID")
        return []
    
    print(f"\n{'='*80}")
    print(f"找到的自定义格式Session ID ({len(custom_results)}个)")
    print(f"{'='*80}")
    
    parsed = []
    for result in custom_results:
        match = result.get('match', '')
        
        # 解析自定义格式
        try:
            # 格式: .{用户ID}:{主会话ID}_{子ID1}.{子ID2}.{子ID3}:Trae...
            pattern = r'\.(\d+):([0-9a-f]{32})_([0-9a-f]{24})\.([0-9a-f]{24})\.([0-9a-f]{24}):Trae'
            m = re.match(pattern, match, re.IGNORECASE)
            
            if m:
                parsed_item = {
                    "full_match": match,
                    "user_id": m.group(1),
                    "main_session_id": m.group(2),
                    "workspace_session_id": m.group(3),
                    "event_id": m.group(4),
                    "related_id": m.group(5),
                    "file": result.get('file'),
                    "context": result.get('context'),
                    "snippet": result.get('snippet'),
                }
                parsed.append(parsed_item)
                
                print(f"\n完整匹配: {match}")
                print(f"  用户ID: {parsed_item['user_id']}")
                print(f"  主会话ID: {parsed_item['main_session_id']}")
                print(f"  工作区会话ID: {parsed_item['workspace_session_id']}")
                print(f"  事件ID: {parsed_item['event_id']}")
                print(f"  相关ID: {parsed_item['related_id']}")
                print(f"  文件: {parsed_item['file']}")
        except Exception as e:
            print(f"  解析错误: {e}")
    
    return parsed

def print_summary(results):
    """打印搜索摘要"""
    # 按类型分组
    grouped = {}
    for result in results:
        pattern = result.get('pattern', 'unknown')
        if pattern not in grouped:
            grouped[pattern] = []
        grouped[pattern].append(result)
    
    print("\n" + "="*80)
    print("搜索结果摘要")
    print("="*80)
    
    for pattern_name, matches in grouped.items():
        if pattern_name == 'error':
            continue
            
        print(f"\n【{pattern_name}】")
        print(f"  匹配数量: {len(matches)}")
        
        unique_matches = list(set(m['match'] for m in matches))
        print(f"  唯一值数量: {len(unique_matches)}")
        
        if unique_matches:
            print(f"  匹配值:")
            for match in unique_matches[:15]:
                count = sum(1 for m in matches if m['match'] == match)
                files = list(set(m['file'] for m in matches if m['match'] == match))
                print(f"    - {match} ({count}次, {len(files)}个文件)")
            
            if len(unique_matches) > 15:
                print(f"    ... 还有 {len(unique_matches) - 15} 个")

def main():
    print("="*80)
    print("TRAE最新数据搜索工具（优化版）")
    print("="*80)
    print(f"搜索时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"重点搜索目录: {KEY_DIRECTORIES}")
    print()
    
    # 搜索重点目录
    all_results = search_key_directories()
    
    # 去重
    unique_results = deduplicate_results(all_results)
    
    print(f"\n{'='*80}")
    print(f"扫描完成！")
    print(f"  总匹配数: {len(all_results)}")
    print(f"  唯一匹配数: {len(unique_results)}")
    print(f"{'='*80}")
    
    # 分析自定义格式
    parsed_custom = analyze_custom_format(unique_results)
    
    # 打印摘要
    print_summary(unique_results)
    
    # 保存结果
    output_file = os.path.join(os.getcwd(), 'search_latest_results.json')
    
    output = {
        "search_time": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        "total_results": len(all_results),
        "unique_results": len(unique_results),
        "parsed_custom_format": parsed_custom,
        "all_results": unique_results
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output, f, indent=2, ensure_ascii=False, default=str)
    
    print(f"\n详细结果已保存到: {output_file}")
    
    # 如果找到了自定义格式，也单独保存
    if parsed_custom:
        custom_file = os.path.join(os.getcwd(), 'custom_session_ids.json')
        with open(custom_file, 'w', encoding='utf-8') as f:
            json.dump(parsed_custom, f, indent=2, ensure_ascii=False)
        print(f"自定义格式Session ID已保存到: {custom_file}")

if __name__ == "__main__":
    main()
