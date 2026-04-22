#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深入分析TRAE workspaceStorage中的state.vscdb文件
重点查找与会话、聊天相关的所有数据
"""

import os
import sqlite3
import json
import base64
import zlib
from datetime import datetime

# 目标数据库路径
DB_PATH = r"C:\Users\ai88\AppData\Roaming\Trae CN\User\workspaceStorage\b096a0cb70b9f3ed2c84e12de697ff26\state.vscdb"

# 关键词列表（用于搜索相关数据）
KEYWORDS = [
    'session', 'chat', 'message', 'conversation', 'dialog',
    'history', 'ai', 'gpt', 'llm', 'model',
    'solo', 'icube', 'trae', 'agent',
    '用户', '会话', '聊天', '消息', '对话',
    '344604964828025'  # 用户ID
]

def decode_value(value):
    """尝试解码BLOB/TEXT值"""
    if value is None:
        return None
    
    if isinstance(value, bytes):
        # 尝试多种解码方式
        # 1. 尝试直接UTF-8解码
        try:
            decoded = value.decode('utf-8')
            # 检查是否是JSON
            if (decoded.startswith('{') or decoded.startswith('[')) and len(decoded) > 2:
                try:
                    return json.loads(decoded)
                except:
                    return decoded
            return decoded
        except:
            pass
        
        # 2. 尝试base64解码
        try:
            decoded = base64.b64decode(value)
            try:
                text = decoded.decode('utf-8')
                if (text.startswith('{') or text.startswith('[')) and len(text) > 2:
                    try:
                        return json.loads(text)
                    except:
                        return text
                return text
            except:
                return f"<Base64解码后的二进制数据，长度: {len(decoded)}>"
        except:
            pass
        
        # 3. 尝试zlib解压
        try:
            decompressed = zlib.decompress(value)
            try:
                text = decompressed.decode('utf-8')
                if (text.startswith('{') or text.startswith('[')) and len(text) > 2:
                    try:
                        return json.loads(text)
                    except:
                        return text
                return text
            except:
                return f"<解压后的二进制数据，长度: {len(decompressed)}>"
        except:
            pass
        
        return f"<二进制数据，长度: {len(value)}>"
    
    elif isinstance(value, str):
        # 检查是否是JSON字符串
        if (value.startswith('{') or value.startswith('[')) and len(value) > 2:
            try:
                return json.loads(value)
            except:
                return value
        return value
    
    return value

def format_value(value, indent=0):
    """格式化输出值"""
    prefix = "  " * indent
    
    if isinstance(value, dict):
        result = f"{prefix}{{\n"
        for k, v in value.items():
            result += f"{prefix}  \"{k}\": {format_value(v, indent + 1)},\n"
        result = result.rstrip(',\n') + f"\n{prefix}}}"
        return result
    
    elif isinstance(value, list):
        if len(value) == 0:
            return "[]"
        result = f"{prefix}[\n"
        for item in value:
            result += f"{format_value(item, indent + 1)},\n"
        result = result.rstrip(',\n') + f"\n{prefix}]"
        return result
    
    elif isinstance(value, str):
        # 截断过长的字符串
        if len(value) > 500:
            return f'"{value[:500]}..." (截断，原长: {len(value)})'
        return f'"{value}"'
    
    else:
        return str(value)

def analyze_database():
    """深入分析数据库"""
    print("=" * 100)
    print("TRAE state.vscdb 深度分析工具")
    print("=" * 100)
    print(f"分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"数据库路径: {DB_PATH}")
    print()
    
    if not os.path.exists(DB_PATH):
        print("错误: 数据库文件不存在")
        return None
    
    try:
        # 连接数据库
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # 1. 获取所有表
        print("=" * 100)
        print("1. 数据库表列表")
        print("=" * 100)
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
        tables = cursor.fetchall()
        
        print(f"共找到 {len(tables)} 个表")
        print()
        
        for table in tables:
            table_name = table[0]
            print(f"\n--- 表: {table_name} ---")
            
            # 获取表结构
            cursor.execute(f"PRAGMA table_info([{table_name}])")
            columns = cursor.fetchall()
            print(f"  列: {', '.join([f'{col[1]}({col[2]})' for col in columns])}")
            
            # 获取行数
            cursor.execute(f"SELECT COUNT(*) FROM [{table_name}]")
            row_count = cursor.fetchone()[0]
            print(f"  行数: {row_count}")
        
        # 2. 详细分析ItemTable（这是主要的数据表）
        print("\n" + "=" * 100)
        print("2. 详细分析 ItemTable 表")
        print("=" * 100)
        
        cursor.execute("SELECT key, value FROM ItemTable")
        rows = cursor.fetchall()
        
        print(f"ItemTable 共有 {len(rows)} 条记录")
        print()
        
        # 按key前缀分组
        key_groups = {}
        all_records = []
        
        for key, value in rows:
            # 解码value
            decoded_value = decode_value(value)
            all_records.append({
                'key': key,
                'raw_value': value,
                'decoded_value': decoded_value
            })
            
            # 提取key前缀（第一个/或:之前的部分）
            prefix = key
            for separator in ['/', ':', '.', '_']:
                if separator in key:
                    prefix = key.split(separator)[0]
                    break
            
            if prefix not in key_groups:
                key_groups[prefix] = []
            key_groups[prefix].append(key)
        
        # 显示key分组
        print("\n--- Key 分组统计 ---")
        for prefix, keys in sorted(key_groups.items(), key=lambda x: len(x[1]), reverse=True):
            print(f"  {prefix}: {len(keys)} 条记录")
        
        # 3. 搜索相关关键词
        print("\n" + "=" * 100)
        print("3. 搜索与会话/聊天相关的记录")
        print("=" * 100)
        
        # 收集所有相关的key
        related_keys = set()
        
        for record in all_records:
            key = record['key']
            value = record['decoded_value']
            
            # 检查key是否包含关键词
            key_lower = key.lower()
            for keyword in KEYWORDS:
                if keyword.lower() in key_lower:
                    related_keys.add(key)
                    break
            
            # 检查value是否包含关键词（如果是字符串或字典）
            if isinstance(value, str):
                value_lower = value.lower()
                for keyword in KEYWORDS:
                    if keyword.lower() in value_lower:
                        related_keys.add(key)
                        break
            elif isinstance(value, (dict, list)):
                # 转换为字符串检查
                try:
                    value_str = json.dumps(value, ensure_ascii=False).lower()
                    for keyword in KEYWORDS:
                        if keyword.lower() in value_str:
                            related_keys.add(key)
                            break
                except:
                    pass
        
        print(f"找到 {len(related_keys)} 条相关记录")
        print()
        
        # 显示相关记录
        if related_keys:
            related_records = [r for r in all_records if r['key'] in related_keys]
            
            # 按key排序
            related_records.sort(key=lambda x: x['key'])
            
            for i, record in enumerate(related_records, 1):
                print(f"\n{'#'*60}")
                print(f"# 相关记录 {i}: {record['key']}")
                print(f"{'#'*60}")
                
                value = record['decoded_value']
                
                if isinstance(value, (dict, list)):
                    print(f"\n值 (JSON格式):")
                    print("-" * 60)
                    try:
                        formatted = json.dumps(value, indent=2, ensure_ascii=False)
                        # 截断过长的输出
                        if len(formatted) > 3000:
                            print(formatted[:3000] + f"\n... (截断，原长: {len(formatted)} 字符)")
                        else:
                            print(formatted)
                    except:
                        print(value)
                else:
                    print(f"\n值:")
                    print("-" * 60)
                    if isinstance(value, str) and len(value) > 1000:
                        print(value[:1000] + f"\n... (截断，原长: {len(value)} 字符)")
                    else:
                        print(value)
        
        # 4. 特别关注用户ID相关的记录
        print("\n" + "=" * 100)
        print("4. 用户ID 344604964828025 相关的记录")
        print("=" * 100)
        
        user_id = '344604964828025'
        user_related = [r for r in all_records if user_id in r['key']]
        
        print(f"找到 {len(user_related)} 条包含用户ID的记录")
        print()
        
        if user_related:
            user_related.sort(key=lambda x: x['key'])
            
            for i, record in enumerate(user_related, 1):
                print(f"\n{'#'*60}")
                print(f"# 用户记录 {i}: {record['key']}")
                print(f"{'#'*60}")
                
                value = record['decoded_value']
                
                if isinstance(value, (dict, list)):
                    print(f"\n值 (JSON格式):")
                    print("-" * 60)
                    try:
                        formatted = json.dumps(value, indent=2, ensure_ascii=False)
                        if len(formatted) > 5000:
                            print(formatted[:5000] + f"\n... (截断)")
                        else:
                            print(formatted)
                    except:
                        print(value)
                else:
                    print(f"\n值: {value}")
        
        # 5. 查找所有key（用于参考）
        print("\n" + "=" * 100)
        print("5. 完整的Key列表 (所有 {len(all_records)} 条记录)")
        print("=" * 100)
        
        all_records.sort(key=lambda x: x['key'])
        for i, record in enumerate(all_records, 1):
            # 显示key和值的类型/预览
            key = record['key']
            value = record['decoded_value']
            
            if isinstance(value, dict):
                value_preview = f"Dict ({len(value)} keys)"
            elif isinstance(value, list):
                value_preview = f"List ({len(value)} items)"
            elif isinstance(value, str):
                if len(value) > 50:
                    value_preview = f'"{value[:50]}..."'
                else:
                    value_preview = f'"{value}"'
            else:
                value_preview = str(value)
            
            print(f"  {i:3d}. {key}")
            print(f"       → {value_preview}")
        
        # 关闭连接
        conn.close()
        
        return all_records
        
    except Exception as e:
        print(f"分析数据库时出错: {e}")
        import traceback
        traceback.print_exc()
        return None

def save_results(records):
    """保存分析结果到文件"""
    if not records:
        return
    
    output_file = os.path.join(os.getcwd(), 'vscdb_analysis.json')
    
    try:
        # 准备可序列化的数据
        serializable = []
        for r in records:
            # 处理raw_value（如果是bytes）
            raw_value = r['raw_value']
            if isinstance(raw_value, bytes):
                # 尝试base64编码
                try:
                    raw_value = base64.b64encode(raw_value).decode('ascii')
                except:
                    raw_value = f"<binary:{len(raw_value)}>"
            
            serializable.append({
                'key': r['key'],
                'raw_value_base64': raw_value,
                'decoded_value': r['decoded_value']
            })
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump({
                'analysis_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'db_path': DB_PATH,
                'total_records': len(serializable),
                'records': serializable
            }, f, indent=2, ensure_ascii=False, default=str)
        
        print(f"\n{'='*100}")
        print(f"分析结果已保存到: {output_file}")
        print(f"{'='*100}")
        
    except Exception as e:
        print(f"保存结果时出错: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    records = analyze_database()
    if records:
        save_results(records)
