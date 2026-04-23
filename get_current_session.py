#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
获取当前对话的Session ID
重点搜索最新的文件和可能的存储位置
"""

import os
import sqlite3
import json
import base64
import zlib
import re
from datetime import datetime

# 重点搜索目录
SEARCH_DIRS = [
    r"C:\Users\ai88\AppData\Roaming\Trae CN\Session Storage",
    r"C:\Users\ai88\AppData\Roaming\Trae CN\User\workspaceStorage\b096a0cb70b9f3ed2c84e12de697ff26",
]

# 自定义格式的正则表达式
CUSTOM_PATTERN = re.compile(
    r'\.344604964828025:([0-9a-f]{32})_([0-9a-f]{24})\.([0-9a-f]{24})\.([0-9a-f]{24}):Trae.*?\((\d{4}/\d{1,2}/\d{1,2}\s+\d{1,2}:\d{1,2}:\d{1,2})\)',
    re.IGNORECASE | re.DOTALL
)

# 用户ID
USER_ID = "344604964828025"

# 工作区会话ID
WORKSPACE_SESSION_ID = "69e942b269e3880c0907ff64"

def decode_value(value):
    """尝试解码各种类型的值"""
    if value is None:
        return None
    
    if isinstance(value, bytes):
        # 尝试多种编码
        for encoding in ['utf-8', 'utf-16', 'utf-16-le', 'latin-1']:
            try:
                return value.decode(encoding)
            except:
                pass
        
        # 尝试base64解码
        try:
            decoded = base64.b64decode(value)
            for encoding in ['utf-8', 'utf-16', 'latin-1']:
                try:
                    return decoded.decode(encoding)
                except:
                    pass
        except:
            pass
        
        # 尝试zlib解压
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

def search_in_text(text):
    """在文本中搜索自定义格式的Session ID"""
    results = []
    
    # 搜索完整的自定义格式（带时间）
    matches = CUSTOM_PATTERN.findall(text)
    for match in matches:
        results.append({
            "type": "custom_format_full",
            "main_session_id": match[0],
            "workspace_session_id": match[1],
            "event_id": match[2],
            "related_id": match[3],
            "timestamp": match[4],
            "full_match": f".344604964828025:{match[0]}_{match[1]}.{match[2]}.{match[3]}:Trae CN.T({match[4]})"
        })
    
    # 搜索不带时间的自定义格式
    simple_pattern = re.compile(
        r'\.344604964828025:([0-9a-f]{32})_([0-9a-f]{24})\.([0-9a-f]{24})\.([0-9a-f]{24}):Trae',
        re.IGNORECASE
    )
    simple_matches = simple_pattern.findall(text)
    for match in simple_matches:
        # 检查是否已经在完整匹配中
        already_found = any(
            r["main_session_id"] == match[0] and 
            r["workspace_session_id"] == match[1] and
            r["event_id"] == match[2] and
            r["related_id"] == match[3]
            for r in results
        )
        if not already_found:
            results.append({
                "type": "custom_format_simple",
                "main_session_id": match[0],
                "workspace_session_id": match[1],
                "event_id": match[2],
                "related_id": match[3],
                "timestamp": None,
                "full_match": f".344604964828025:{match[0]}_{match[1]}.{match[2]}.{match[3]}:Trae"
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
                        decoded = decode_value(value)
                        
                        if isinstance(decoded, str):
                            found = search_in_text(decoded)
                            for f in found:
                                f["file"] = db_path
                                f["table"] = table_name
                                f["row"] = row_idx
                                f["col"] = col_name
                                results.append(f)
                        
                        # 尝试JSON解析
                        try:
                            if isinstance(decoded, str) and (decoded.startswith('{') or decoded.startswith('[')):
                                parsed = json.loads(decoded)
                                json_str = json.dumps(parsed, ensure_ascii=False)
                                found = search_in_text(json_str)
                                for f in found:
                                    f["file"] = db_path
                                    f["table"] = table_name
                                    f["row"] = row_idx
                                    f["col"] = col_name
                                    f["source"] = "JSON"
                                    results.append(f)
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
        
        # 尝试多种编码
        for encoding in ['utf-8', 'utf-16', 'utf-16-le', 'latin-1']:
            try:
                decoded = content.decode(encoding)
                found = search_in_text(decoded)
                for f in found:
                    f["file"] = file_path
                    f["encoding"] = encoding
                    results.append(f)
            except:
                pass
        
        # 尝试分块搜索
        chunk_size = 16384
        for i in range(0, len(content), chunk_size):
            chunk = content[i:i+chunk_size]
            
            for encoding in ['utf-8', 'utf-16', 'latin-1']:
                try:
                    decoded = chunk.decode(encoding, errors='ignore')
                    found = search_in_text(decoded)
                    for f in found:
                        f["file"] = file_path
                        f["chunk"] = i // chunk_size
                        f["encoding"] = encoding
                        results.append(f)
                except:
                    pass
                    
    except Exception as e:
        pass
    
    return results

def get_file_modification_time(file_path):
    """获取文件修改时间"""
    try:
        mtime = os.path.getmtime(file_path)
        return datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M:%S')
    except:
        return "Unknown"

def main():
    print("="*100)
    print("获取当前对话的Session ID")
    print("="*100)
    print(f"搜索时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    all_results = []
    
    # 搜索所有目录
    for base_dir in SEARCH_DIRS:
        print(f"\n{'='*80}")
        print(f"搜索目录: {base_dir}")
        print(f"{'='*80}")
        
        if not os.path.exists(base_dir):
            print(f"  目录不存在")
            continue
        
        # 获取目录中的所有文件，按修改时间排序
        files_to_search = []
        for root, dirs, files in os.walk(base_dir):
            for file_name in files:
                file_path = os.path.join(root, file_name)
                ext = os.path.splitext(file_name)[1].lower()
                
                # 只搜索可能包含Session ID的文件
                if ext in ['.db', '.sqlite', '.sqlite3', '.vscdb', '.ldb', '.log']:
                    files_to_search.append(file_path)
        
        # 按修改时间排序（最新的在前）
        files_to_search.sort(key=lambda x: os.path.getmtime(x) if os.path.exists(x) else 0, reverse=True)
        
        print(f"  找到 {len(files_to_search)} 个相关文件（按修改时间排序）")
        print()
        
        # 搜索每个文件
        for file_path in files_to_search[:20]:  # 只搜索最新的20个文件
            mtime = get_file_modification_time(file_path)
            ext = os.path.splitext(file_path)[1].lower()
            
            print(f"  [文件] {file_path}")
            print(f"         修改时间: {mtime}")
            
            results = []
            
            if ext in ['.db', '.sqlite', '.sqlite3', '.vscdb']:
                results = analyze_sqlite_db(file_path)
            elif ext in ['.ldb', '.log']:
                results = analyze_leveldb_file(file_path)
            
            if results:
                print(f"         找到 {len(results)} 个匹配")
                all_results.extend(results)
            else:
                print(f"         未找到匹配")
    
    # 去重
    unique_results = []
    seen = set()
    for result in all_results:
        key = (
            result.get("main_session_id", ""),
            result.get("workspace_session_id", ""),
            result.get("event_id", ""),
            result.get("related_id", "")
        )
        if key not in seen:
            seen.add(key)
            unique_results.append(result)
    
    # 按时间排序
    unique_results.sort(
        key=lambda x: x.get("timestamp", "0000/00/00 00:00:00"),
        reverse=True
    )
    
    # 显示结果
    print(f"\n{'='*100}")
    print(f"搜索结果")
    print(f"{'='*100}")
    print(f"总匹配数: {len(all_results)}")
    print(f"唯一匹配数: {len(unique_results)}")
    print()
    
    if unique_results:
        print(f"\n找到的自定义格式Session ID（按时间排序）:")
        print(f"{'='*100}")
        
        for i, result in enumerate(unique_results, 1):
            print(f"\n【{i}】")
            print(f"  完整匹配: {result.get('full_match', 'N/A')}")
            print(f"  类型: {result.get('type', 'N/A')}")
            print(f"  主会话ID: {result.get('main_session_id', 'N/A')}")
            print(f"  工作区会话ID: {result.get('workspace_session_id', 'N/A')}")
            print(f"  事件ID: {result.get('event_id', 'N/A')}")
            print(f"  相关ID: {result.get('related_id', 'N/A')}")
            print(f"  时间戳: {result.get('timestamp', 'N/A')}")
            print(f"  来源文件: {result.get('file', 'N/A')}")
            if 'table' in result:
                print(f"  表: {result.get('table')}, 行: {result.get('row')}, 列: {result.get('col')}")
        
        # 显示最新的
        print(f"\n{'='*100}")
        print(f"最新的自定义格式Session ID:")
        print(f"{'='*100}")
        latest = unique_results[0]
        print(f"\n完整格式: {latest.get('full_match', 'N/A')}")
        print(f"\n解析:")
        print(f"  用户ID: 344604964828025")
        print(f"  主会话ID: {latest.get('main_session_id', 'N/A')}")
        print(f"  工作区会话ID: {latest.get('workspace_session_id', 'N/A')}")
        print(f"  事件ID: {latest.get('event_id', 'N/A')}")
        print(f"  相关ID: {latest.get('related_id', 'N/A')}")
        print(f"  时间: {latest.get('timestamp', 'N/A')}")
    else:
        print(f"\n未找到自定义格式的Session ID")
        print(f"\n可能的原因:")
        print(f"  1. 当前对话的Session ID还没有被写入到磁盘")
        print(f"  2. Session ID存储在其他位置")
        print(f"  3. 需要使用TRAE界面的方法获取（点击聊天片段右上角的Trae头像）")
    
    # 保存结果
    if unique_results:
        output_file = os.path.join(os.getcwd(), 'current_session_ids.json')
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump({
                "search_time": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                "total_results": len(all_results),
                "unique_results": len(unique_results),
                "results": unique_results
            }, f, indent=2, ensure_ascii=False)
        
        print(f"\n结果已保存到: {output_file}")

if __name__ == "__main__":
    main()
