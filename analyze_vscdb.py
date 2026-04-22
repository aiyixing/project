#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
分析TRAE workspaceStorage中的state.vscdb (SQLite) 文件
"""

import os
import sqlite3
import json
from datetime import datetime

# TRAE workspaceStorage路径
WORKSPACE_STORAGE_PATH = r"C:\Users\ai88\AppData\Roaming\Trae CN\User\workspaceStorage"

def list_workspace_folders():
    """列出所有workspace文件夹"""
    print("=" * 80)
    print("TRAE workspaceStorage 目录分析")
    print("=" * 80)
    print(f"路径: {WORKSPACE_STORAGE_PATH}")
    print()
    
    if not os.path.exists(WORKSPACE_STORAGE_PATH):
        print("错误: 目录不存在")
        return []
    
    # 获取所有子目录
    folders = []
    for item in os.listdir(WORKSPACE_STORAGE_PATH):
        item_path = os.path.join(WORKSPACE_STORAGE_PATH, item)
        if os.path.isdir(item_path):
            # 检查是否有state.vscdb文件
            vscdb_path = os.path.join(item_path, 'state.vscdb')
            has_vscdb = os.path.exists(vscdb_path)
            
            # 检查是否有workspace.json
            workspace_json_path = os.path.join(item_path, 'workspace.json')
            has_workspace_json = os.path.exists(workspace_json_path)
            
            # 获取修改时间
            try:
                mtime = os.path.getmtime(item_path)
                dt = datetime.fromtimestamp(mtime)
                mtime_str = dt.strftime('%Y-%m-%d %H:%M:%S')
            except:
                mtime_str = '未知'
            
            # 获取文件数量
            try:
                file_count = len(os.listdir(item_path))
            except:
                file_count = 0
            
            folders.append({
                'name': item,
                'path': item_path,
                'vscdb_path': vscdb_path,
                'has_vscdb': has_vscdb,
                'has_workspace_json': has_workspace_json,
                'mtime': mtime_str,
                'mtime_timestamp': mtime if 'mtime' in dir() else 0,
                'file_count': file_count
            })
    
    # 按修改时间排序
    folders.sort(key=lambda x: x['mtime_timestamp'], reverse=True)
    
    print(f"找到 {len(folders)} 个workspace文件夹")
    print()
    
    if folders:
        print("最新的10个workspace文件夹 (按修改时间排序):")
        print("-" * 100)
        print(f"{'序号':<4} {'修改时间':<20} {'文件夹名':<40} {'文件数':<8} {'vscdb':<6} {'json':<6}")
        print("-" * 100)
        
        for i, f in enumerate(folders[:10], 1):
            vscdb_mark = '✓' if f['has_vscdb'] else '✗'
            json_mark = '✓' if f['has_workspace_json'] else '✗'
            print(f"{i:<4} {f['mtime']:<20} {f['name']:<40} {f['file_count']:<8} {vscdb_mark:<6} {json_mark:<6}")
            print(f"     路径: {f['path']}")
    
    return folders

def analyze_sqlite_db(db_path):
    """分析SQLite数据库"""
    print("\n" + "=" * 80)
    print(f"分析SQLite数据库: {os.path.basename(db_path)}")
    print("=" * 80)
    print(f"完整路径: {db_path}")
    print()
    
    if not os.path.exists(db_path):
        print("错误: 数据库文件不存在")
        return None
    
    try:
        # 连接数据库
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 获取所有表
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
        tables = cursor.fetchall()
        
        print(f"数据库中共有 {len(tables)} 个表")
        print()
        
        if tables:
            print("表列表:")
            print("-" * 60)
            for table in tables:
                table_name = table[0]
                
                # 获取表的行数
                try:
                    cursor.execute(f"SELECT COUNT(*) FROM [{table_name}]")
                    row_count = cursor.fetchone()[0]
                except:
                    row_count = 'N/A'
                
                # 获取表结构
                try:
                    cursor.execute(f"PRAGMA table_info([{table_name}])")
                    columns = cursor.fetchall()
                    column_info = ', '.join([f"{col[1]}({col[2]})" for col in columns[:3]])
                    if len(columns) > 3:
                        column_info += f"... +{len(columns)-3}列"
                except:
                    column_info = 'N/A'
                
                print(f"  表名: {table_name}")
                print(f"    行数: {row_count}")
                print(f"    列: {column_info}")
                print()
            
            # 特别关注可能包含会话数据的表
            session_tables = ['ItemTable', 'storage', 'cache', 'settings']
            for st in session_tables:
                if any(t[0] == st for t in tables):
                    print(f"\n{'='*60}")
                    print(f"详细分析表: {st}")
                    print(f"{'='*60}")
                    
                    try:
                        # 获取表结构
                        cursor.execute(f"PRAGMA table_info([{st}])")
                        columns = cursor.fetchall()
                        
                        print(f"\n表结构:")
                        print("-" * 40)
                        for col in columns:
                            print(f"  {col[1]}: {col[2]}")
                        
                        # 获取行数
                        cursor.execute(f"SELECT COUNT(*) FROM [{st}]")
                        row_count = cursor.fetchone()[0]
                        print(f"\n总行数: {row_count}")
                        
                        # 如果行数较少，显示所有数据
                        if row_count <= 50 and row_count > 0:
                            print(f"\n表数据 (前{row_count}行):")
                            print("-" * 80)
                            
                            # 获取列名
                            column_names = [col[1] for col in columns]
                            
                            # 获取数据
                            cursor.execute(f"SELECT * FROM [{st}]")
                            rows = cursor.fetchall()
                            
                            for row_idx, row in enumerate(rows, 1):
                                print(f"\n--- 行 {row_idx} ---")
                                for col_name, value in zip(column_names, row):
                                    # 尝试解析JSON
                                    try:
                                        if isinstance(value, str) and (value.startswith('{') or value.startswith('[')):
                                            parsed = json.loads(value)
                                            value_str = json.dumps(parsed, indent=2, ensure_ascii=False)
                                        else:
                                            value_str = str(value)
                                    except:
                                        value_str = str(value)
                                    
                                    # 截断过长的内容
                                    if len(value_str) > 500:
                                        value_str = value_str[:500] + "... (截断，原长: " + str(len(value_str)) + ")"
                                    
                                    print(f"  {col_name}: {value_str}")
                        
                        elif row_count > 50:
                            # 如果行数较多，只显示前10行
                            print(f"\n表数据 (前10行，共{row_count}行):")
                            print("-" * 80)
                            
                            column_names = [col[1] for col in columns]
                            cursor.execute(f"SELECT * FROM [{st}] LIMIT 10")
                            rows = cursor.fetchall()
                            
                            for row_idx, row in enumerate(rows, 1):
                                print(f"\n--- 行 {row_idx} ---")
                                for col_name, value in zip(column_names, row):
                                    try:
                                        if isinstance(value, str) and (value.startswith('{') or value.startswith('[')):
                                            parsed = json.loads(value)
                                            value_str = json.dumps(parsed, indent=2, ensure_ascii=False)
                                        else:
                                            value_str = str(value)
                                    except:
                                        value_str = str(value)
                                    
                                    if len(value_str) > 300:
                                        value_str = value_str[:300] + "... (截断)"
                                    
                                    print(f"  {col_name}: {value_str}")
                        
                        # 搜索包含session或chat的内容
                        print(f"\n{'='*60}")
                        print(f"搜索包含 'session' 或 'chat' 的内容")
                        print(f"{'='*60}")
                        
                        try:
                            # 遍历所有列，搜索关键词
                            for col in columns:
                                col_name = col[1]
                                
                                # 搜索包含session的内容
                                try:
                                    cursor.execute(
                                        f"SELECT [{col_name}] FROM [{st}] WHERE [{col_name}] LIKE '%session%' OR [{col_name}] LIKE '%chat%' OR [{col_name}] LIKE '%会话%'"
                                    )
                                    matches = cursor.fetchall()
                                    
                                    if matches:
                                        print(f"\n在列 '{col_name}' 中找到 {len(matches)} 个匹配:")
                                        for match in matches[:5]:  # 只显示前5个
                                            value = match[0]
                                            try:
                                                if isinstance(value, str) and (value.startswith('{') or value.startswith('[')):
                                                    parsed = json.loads(value)
                                                    value_str = json.dumps(parsed, indent=2, ensure_ascii=False)
                                                else:
                                                    value_str = str(value)
                                            except:
                                                value_str = str(value)
                                            
                                            if len(value_str) > 500:
                                                value_str = value_str[:500] + "... (截断)"
                                            
                                            print(f"\n  {value_str}")
                                except:
                                    pass
                        except Exception as e:
                            print(f"  搜索时出错: {e}")
                            
                    except Exception as e:
                        print(f"  分析表时出错: {e}")
                        import traceback
                        traceback.print_exc()
        
        # 关闭连接
        conn.close()
        
        return tables
        
    except Exception as e:
        print(f"连接数据库时出错: {e}")
        import traceback
        traceback.print_exc()
        return None

def read_workspace_json(json_path):
    """读取workspace.json文件"""
    print("\n" + "=" * 80)
    print(f"读取workspace.json: {os.path.basename(os.path.dirname(json_path))}")
    print("=" * 80)
    
    if not os.path.exists(json_path):
        print("错误: 文件不存在")
        return None
    
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 尝试解析JSON
        try:
            data = json.loads(content)
            print(f"JSON内容:")
            print(json.dumps(data, indent=2, ensure_ascii=False))
            return data
        except:
            print(f"原始内容 (非JSON):")
            print(content[:1000] if len(content) > 1000 else content)
            return content
            
    except Exception as e:
        print(f"读取文件时出错: {e}")
        return None

def main():
    """主函数"""
    print("=" * 80)
    print("TRAE workspaceStorage 分析工具")
    print("=" * 80)
    print(f"当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # 列出所有workspace文件夹
    folders = list_workspace_folders()
    
    if not folders:
        print("\n没有找到任何workspace文件夹")
        return
    
    # 分析最新的几个workspace
    print("\n" + "=" * 80)
    print("开始分析最新的3个workspace文件夹")
    print("=" * 80)
    
    for i, folder in enumerate(folders[:3], 1):
        print(f"\n{'#'*60}")
        print(f"# 分析第 {i} 个workspace: {folder['name']}")
        print(f"{'#'*60}")
        
        # 读取workspace.json
        if folder['has_workspace_json']:
            json_path = os.path.join(folder['path'], 'workspace.json')
            read_workspace_json(json_path)
        
        # 分析state.vscdb
        if folder['has_vscdb']:
            analyze_sqlite_db(folder['vscdb_path'])

if __name__ == "__main__":
    main()
