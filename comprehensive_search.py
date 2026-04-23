#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
全面搜索TRAE数据目录中的所有Session ID相关信息
搜索范围：LevelDB文件、SQLite数据库文件、所有文本/二进制文件
"""

import os
import sqlite3
import json
import base64
import zlib
import re
from datetime import datetime
from pathlib import Path

# TRAE数据目录
TRAE_DATA_DIRS = [
    r"C:\Users\ai88\AppData\Roaming\Trae CN",
    r"C:\Users\ai88\AppData\Local\Trae CN",
]

# 已知的ID（用于搜索）
KNOWN_IDS = {
    "user_id": "344604964828025",
    "workspace_session_id": "69e942b269e3880c0907ff64",
    "chatstore_session_id": "69e8bc5469e3880c0907f8ef",
    "uuid_example": "eb4edd38-ae71-4a36-99cc-d4b89f91a013",
}

# 搜索模式
SEARCH_PATTERNS = {
    "uuid": re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', re.IGNORECASE),
    "hex_24": re.compile(r'[0-9a-f]{24}', re.IGNORECASE),
    "hex_32": re.compile(r'[0-9a-f]{32}', re.IGNORECASE),
    "custom_format": re.compile(r'\.344604964828025:[0-9a-f]{32}_[0-9a-f]{24}\.[0-9a-f]{24}\.[0-9a-f]{24}:Trae', re.IGNORECASE),
}

# 文件扩展名
DB_EXTENSIONS = ['.db', '.sqlite', '.sqlite3', '.vscdb']
LDB_EXTENSIONS = ['.ldb', '.log']
TEXT_EXTENSIONS = ['.json', '.txt', '.log', '.config', '.settings', '.md', '.csv']

def decode_value(value):
    """尝试解码各种类型的值"""
    if value is None:
        return None
    
    if isinstance(value, bytes):
        # 尝试多种解码方式
        # 1. UTF-8
        try:
            return value.decode('utf-8')
        except:
            pass
        
        # 2. UTF-16
        try:
            return value.decode('utf-16')
        except:
            pass
        
        # 3. UTF-16 LE
        try:
            return value.decode('utf-16-le')
        except:
            pass
        
        # 4. Base64解码后再尝试
        try:
            decoded = base64.b64decode(value)
            for encoding in ['utf-8', 'utf-16', 'utf-16-le', 'latin-1']:
                try:
                    return decoded.decode(encoding)
                except:
                    pass
        except:
            pass
        
        # 5. Zlib解压
        try:
            decompressed = zlib.decompress(value)
            for encoding in ['utf-8', 'utf-16', 'utf-16-le', 'latin-1']:
                try:
                    return decompressed.decode(encoding)
                except:
                    pass
        except:
            pass
        
        # 6. 最后尝试latin-1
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
            # 查找上下文
            start_idx = max(0, text.find(match) - 50)
            end_idx = min(len(text), text.find(match) + len(match) + 50)
            context_snippet = text[start_idx:end_idx].replace('\n', ' ').replace('\r', '')
            
            results.append({
                "pattern": pattern_name,
                "match": match,
                "file": str(file_path),
                "context": context,
                "snippet": context_snippet,
                "found_at": datetime.now().isoformat()
            })
    
    # 搜索已知ID
    for id_name, id_value in KNOWN_IDS.items():
        if id_value in text:
            start_idx = max(0, text.find(id_value) - 50)
            end_idx = min(len(text), text.find(id_value) + len(id_value) + 50)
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
        
        # 获取所有表
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
        tables = cursor.fetchall()
        
        for table in tables:
            table_name = table[0]
            
            try:
                # 获取表数据
                cursor.execute(f"SELECT * FROM [{table_name}]")
                rows = cursor.fetchall()
                
                # 获取列名
                cursor.execute(f"PRAGMA table_info([{table_name}])")
                columns = [col[1] for col in cursor.fetchall()]
                
                for row_idx, row in enumerate(rows):
                    for col_idx, value in enumerate(row):
                        if value is None:
                            continue
                        
                        col_name = columns[col_idx] if col_idx < len(columns) else f"col_{col_idx}"
                        
                        # 解码值
                        decoded = decode_value(value)
                        
                        # 在解码后的值中搜索
                        if isinstance(decoded, str):
                            found = search_in_text(decoded, db_path, f"Table: {table_name}, Row: {row_idx}, Col: {col_name}")
                            results.extend(found)
                        
                        # 尝试JSON解析
                        try:
                            if isinstance(decoded, str) and (decoded.startswith('{') or decoded.startswith('[')):
                                parsed = json.loads(decoded)
                                json_str = json.dumps(parsed, ensure_ascii=False)
                                found = search_in_text(json_str, db_path, f"Table: {table_name}, Row: {row_idx}, Col: {col_name} (JSON)")
                                results.extend(found)
                        except:
                            pass
                            
            except Exception as e:
                results.append({
                    "pattern": "error",
                    "match": f"Error reading table {table_name}",
                    "file": str(db_path),
                    "context": str(e),
                    "snippet": "",
                    "found_at": datetime.now().isoformat()
                })
        
        conn.close()
        
    except Exception as e:
        results.append({
            "pattern": "error",
            "match": "Error opening database",
            "file": str(db_path),
            "context": str(e),
            "snippet": "",
            "found_at": datetime.now().isoformat()
        })
    
    return results

def analyze_leveldb_file(file_path):
    """分析LevelDB文件（.ldb和.log文件）"""
    results = []
    
    try:
        with open(file_path, 'rb') as f:
            content = f.read()
        
        # 尝试多种解码方式
        for encoding in ['utf-8', 'utf-16', 'utf-16-le', 'latin-1']:
            try:
                decoded = content.decode(encoding)
                found = search_in_text(decoded, file_path, f"LevelDB file ({encoding})")
                results.extend(found)
            except:
                pass
        
        # 尝试分块搜索（可能是二进制混合文本）
        chunk_size = 8192
        for i in range(0, len(content), chunk_size):
            chunk = content[i:i+chunk_size]
            
            # 尝试解码
            for encoding in ['utf-8', 'utf-16', 'utf-16-le', 'latin-1']:
                try:
                    decoded = chunk.decode(encoding, errors='ignore')
                    found = search_in_text(decoded, file_path, f"LevelDB chunk {i//chunk_size} ({encoding})")
                    results.extend(found)
                except:
                    pass
                    
    except Exception as e:
        results.append({
            "pattern": "error",
            "match": "Error reading LevelDB file",
            "file": str(file_path),
            "context": str(e),
            "snippet": "",
            "found_at": datetime.now().isoformat()
        })
    
    return results

def analyze_text_file(file_path):
    """分析文本文件"""
    results = []
    
    try:
        # 尝试多种编码
        for encoding in ['utf-8', 'utf-16', 'utf-16-le', 'gbk', 'gb2312', 'latin-1']:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    content = f.read()
                
                found = search_in_text(content, file_path, f"Text file ({encoding})")
                results.extend(found)
                break  # 如果成功读取，就不用尝试其他编码了
            except UnicodeDecodeError:
                continue
            except Exception:
                continue
                
    except Exception as e:
        results.append({
            "pattern": "error",
            "match": "Error reading text file",
            "file": str(file_path),
            "context": str(e),
            "snippet": "",
            "found_at": datetime.now().isoformat()
        })
    
    return results

def search_directory(directory):
    """搜索整个目录"""
    all_results = []
    files_scanned = 0
    
    print(f"\n{'='*100}")
    print(f"搜索目录: {directory}")
    print(f"{'='*100}")
    
    if not os.path.exists(directory):
        print(f"目录不存在: {directory}")
        return []
    
    for root, dirs, files in os.walk(directory):
        # 跳过node_modules等目录
        dirs[:] = [d for d in dirs if d not in ['node_modules', '.git', '__pycache__']]
        
        for file_name in files:
            file_path = os.path.join(root, file_name)
            ext = os.path.splitext(file_name)[1].lower()
            
            files_scanned += 1
            
            # 显示进度
            if files_scanned % 50 == 0:
                print(f"  已扫描 {files_scanned} 个文件...")
            
            try:
                # SQLite数据库
                if ext in DB_EXTENSIONS:
                    print(f"  [DB] {file_path}")
                    results = analyze_sqlite_db(file_path)
                    if results:
                        print(f"        找到 {len(results)} 个匹配")
                    all_results.extend(results)
                
                # LevelDB文件
                elif ext in LDB_EXTENSIONS:
                    print(f"  [LDB] {file_path}")
                    results = analyze_leveldb_file(file_path)
                    if results:
                        print(f"        找到 {len(results)} 个匹配")
                    all_results.extend(results)
                
                # 文本文件
                elif ext in TEXT_EXTENSIONS:
                    # 只分析可能包含相关信息的文件
                    if any(keyword in file_name.lower() for keyword in ['session', 'chat', 'state', 'config', 'log', 'setting', 'user', 'agent', 'memento']):
                        print(f"  [TXT] {file_path}")
                        results = analyze_text_file(file_path)
                        if results:
                            print(f"        找到 {len(results)} 个匹配")
                        all_results.extend(results)
                        
            except Exception as e:
                print(f"  [ERROR] {file_path}: {e}")
    
    print(f"\n扫描完成！共扫描 {files_scanned} 个文件")
    
    return all_results

def deduplicate_results(results):
    """对结果去重"""
    seen = set()
    unique = []
    
    for result in results:
        # 创建唯一键
        key = (result.get('match', ''), result.get('file', ''), result.get('pattern', ''))
        
        if key not in seen:
            seen.add(key)
            unique.append(result)
    
    return unique

def save_results(results, output_file):
    """保存搜索结果"""
    # 去重
    unique_results = deduplicate_results(results)
    
    # 按类型分组
    grouped = {}
    for result in unique_results:
        pattern = result.get('pattern', 'unknown')
        if pattern not in grouped:
            grouped[pattern] = []
        grouped[pattern].append(result)
    
    # 准备输出
    output = {
        "search_time": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        "directories_searched": TRAE_DATA_DIRS,
        "known_ids": KNOWN_IDS,
        "total_results": len(results),
        "unique_results": len(unique_results),
        "grouped_results": grouped,
        "all_results": unique_results
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output, f, indent=2, ensure_ascii=False, default=str)
    
    return grouped

def print_summary(grouped):
    """打印搜索摘要"""
    print("\n" + "="*100)
    print("搜索结果摘要")
    print("="*100)
    
    for pattern_name, matches in grouped.items():
        if pattern_name == 'error':
            continue
            
        print(f"\n【{pattern_name}】")
        print(f"  匹配数量: {len(matches)}")
        
        # 显示唯一值
        unique_matches = list(set(m['match'] for m in matches))
        print(f"  唯一值数量: {len(unique_matches)}")
        
        if unique_matches:
            print(f"  匹配值:")
            for match in unique_matches[:10]:  # 只显示前10个
                # 显示出现次数
                count = sum(1 for m in matches if m['match'] == match)
                # 显示出现的文件
                files = list(set(m['file'] for m in matches if m['match'] == match))
                print(f"    - {match} ({count}次, 文件: {len(files)}个)")
            
            if len(unique_matches) > 10:
                print(f"    ... 还有 {len(unique_matches) - 10} 个")

def main():
    print("="*100)
    print("TRAE数据目录全面搜索工具")
    print("="*100)
    print(f"搜索时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"搜索目录: {TRAE_DATA_DIRS}")
    print()
    
    all_results = []
    
    # 搜索所有目录
    for directory in TRAE_DATA_DIRS:
        results = search_directory(directory)
        all_results.extend(results)
    
    # 保存结果
    output_file = os.path.join(os.getcwd(), 'comprehensive_search_results.json')
    grouped = save_results(all_results, output_file)
    
    # 打印摘要
    print_summary(grouped)
    
    print(f"\n{'='*100}")
    print(f"详细结果已保存到: {output_file}")
    print(f"{'='*100}")

if __name__ == "__main__":
    main()
