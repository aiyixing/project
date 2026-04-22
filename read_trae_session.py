#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
脚本用于读取TRAE的Session Storage目录中的LevelDB数据库
"""

import os
import sys
import json
from datetime import datetime

# Session Storage目录路径
SESSION_STORAGE_PATH = r"C:\Users\ai88\AppData\Roaming\Trae CN\Session Storage"

def list_session_storage_files():
    """列出Session Storage目录中的所有文件"""
    print("=" * 80)
    print("TRAE Session Storage 目录文件列表")
    print("=" * 80)
    print(f"目录路径: {SESSION_STORAGE_PATH}")
    print()
    
    if not os.path.exists(SESSION_STORAGE_PATH):
        print("错误: Session Storage目录不存在!")
        return
    
    files = os.listdir(SESSION_STORAGE_PATH)
    print(f"文件总数: {len(files)}")
    print()
    
    # 按文件类型分类
    file_types = {}
    for file_name in files:
        file_path = os.path.join(SESSION_STORAGE_PATH, file_name)
        if os.path.isfile(file_path):
            ext = os.path.splitext(file_name)[1].lower()
            if ext not in file_types:
                file_types[ext] = []
            file_types[ext].append(file_name)
        elif os.path.isdir(file_path):
            if 'directories' not in file_types:
                file_types['directories'] = []
            file_types['directories'].append(file_name)
    
    # 打印文件类型统计
    print("文件类型统计:")
    for ext, file_list in file_types.items():
        if ext == 'directories':
            print(f"  目录: {len(file_list)} 个")
        else:
            print(f"  {ext}: {len(file_list)} 个")
    print()
    
    # 打印详细文件列表
    print("详细文件列表:")
    for ext, file_list in file_types.items():
        if ext == 'directories':
            print(f"\n[目录]")
        else:
            print(f"\n[{ext} 文件]")
        
        for file_name in sorted(file_list):
            file_path = os.path.join(SESSION_STORAGE_PATH, file_name)
            size = os.path.getsize(file_path)
            mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
            print(f"  {file_name:40s} - {size:10d} 字节 - 修改时间: {mtime.strftime('%Y-%m-%d %H:%M:%S')}")

def try_read_log_files():
    """尝试读取.log文件（LevelDB的预写日志）"""
    print("\n" + "=" * 80)
    print("尝试读取.log文件（LevelDB预写日志）")
    print("=" * 80)
    
    log_files = [f for f in os.listdir(SESSION_STORAGE_PATH) if f.endswith('.log')]
    
    if not log_files:
        print("没有找到.log文件")
        return
    
    for log_file in sorted(log_files):
        log_path = os.path.join(SESSION_STORAGE_PATH, log_file)
        print(f"\n--- {log_file} ---")
        
        try:
            with open(log_path, 'rb') as f:
                content = f.read()
            
            # 尝试将二进制内容转换为可读格式
            # 首先尝试UTF-8解码
            try:
                text_content = content.decode('utf-8', errors='replace')
                # 打印前1000个字符
                print(f"文件大小: {len(content)} 字节")
                print(f"内容预览 (前2000字符):")
                print("-" * 40)
                print(text_content[:2000])
                print("-" * 40)
            except Exception as e:
                print(f"UTF-8解码失败: {e}")
                # 尝试使用hexdump格式显示
                print(f"Hexdump预览 (前500字节):")
                print("-" * 40)
                hex_content = content[:500].hex()
                for i in range(0, len(hex_content), 32):
                    line = hex_content[i:i+32]
                    # 添加空格分隔
                    formatted = ' '.join([line[j:j+2] for j in range(0, len(line), 2)])
                    # 添加ASCII表示
                    ascii_repr = ''
                    for j in range(0, len(line), 2):
                        byte_val = int(line[j:j+2], 16)
                        if 32 <= byte_val <= 126:
                            ascii_repr += chr(byte_val)
                        else:
                            ascii_repr += '.'
                    print(f"{i//2:04x}: {formatted:<48s} {ascii_repr}")
                print("-" * 40)
                
        except Exception as e:
            print(f"读取文件失败: {e}")

def try_read_ldb_files():
    """尝试读取.ldb文件（LevelDB的数据文件）"""
    print("\n" + "=" * 80)
    print("尝试读取.ldb文件（LevelDB数据文件）")
    print("=" * 80)
    
    ldb_files = [f for f in os.listdir(SESSION_STORAGE_PATH) if f.endswith('.ldb')]
    
    if not ldb_files:
        print("没有找到.ldb文件")
        return
    
    for ldb_file in sorted(ldb_files):
        ldb_path = os.path.join(SESSION_STORAGE_PATH, ldb_file)
        print(f"\n--- {ldb_file} ---")
        
        try:
            with open(ldb_path, 'rb') as f:
                content = f.read()
            
            print(f"文件大小: {len(content)} 字节")
            
            # 搜索可能的字符串
            # 搜索常见的字符串模式
            search_patterns = [
                b'session', b'Session', b'SESSION',
                b'id', b'ID', b'Id',
                b'token', b'Token', b'TOKEN',
                b'user', b'User', b'USER',
                b'chat', b'Chat', b'CHAT',
                b'trae', b'Trae', b'TRAE',
                b'http', b'https',
            ]
            
            print(f"\n搜索常见字符串模式:")
            found_patterns = {}
            for pattern in search_patterns:
                if pattern in content:
                    # 找到所有匹配位置
                    positions = []
                    start = 0
                    while True:
                        pos = content.find(pattern, start)
                        if pos == -1:
                            break
                        positions.append(pos)
                        start = pos + 1
                    
                    found_patterns[pattern.decode('utf-8', errors='ignore')] = len(positions)
                    
                    # 打印前几个匹配的上下文
                    if positions:
                        print(f"\n找到 '{pattern.decode('utf-8', errors='ignore')}' 模式 {len(positions)} 次")
                        for i, pos in enumerate(positions[:3]):
                            # 显示匹配位置前后的内容
                            start_ctx = max(0, pos - 20)
                            end_ctx = min(len(content), pos + len(pattern) + 50)
                            ctx = content[start_ctx:end_ctx]
                            
                            # 尝试转换为可读格式
                            try:
                                ctx_text = ctx.decode('utf-8', errors='replace')
                            except:
                                ctx_text = ctx.hex()
                            
                            print(f"  匹配 {i+1} (位置 {pos}):")
                            print(f"    上下文: {repr(ctx_text)[:200]}")
            
            if found_patterns:
                print(f"\n找到的模式统计:")
                for pattern, count in found_patterns.items():
                    print(f"  {pattern}: {count} 次")
            else:
                print(f"没有找到常见的字符串模式")
            
            # 尝试hexdump显示文件开头
            print(f"\n文件开头Hexdump (前200字节):")
            print("-" * 40)
            hex_content = content[:200].hex()
            for i in range(0, len(hex_content), 32):
                line = hex_content[i:i+32]
                formatted = ' '.join([line[j:j+2] for j in range(0, len(line), 2)])
                ascii_repr = ''
                for j in range(0, len(line), 2):
                    byte_val = int(line[j:j+2], 16)
                    if 32 <= byte_val <= 126:
                        ascii_repr += chr(byte_val)
                    else:
                        ascii_repr += '.'
                print(f"{i//2:04x}: {formatted:<48s} {ascii_repr}")
            print("-" * 40)
                
        except Exception as e:
            print(f"读取文件失败: {e}")

def check_for_leveldb_library():
    """检查是否有可用的LevelDB库"""
    print("\n" + "=" * 80)
    print("检查可用的LevelDB库")
    print("=" * 80)
    
    libraries_to_check = [
        ('leveldb', 'leveldb'),
        ('plyvel', 'plyvel'),
        ('pocketbase', 'pocketbase'),
        ('leveldb_py', 'leveldb-py'),
    ]
    
    available_libs = []
    for lib_name, import_name in libraries_to_check:
        try:
            __import__(import_name)
            print(f"✓ 找到库: {lib_name}")
            available_libs.append(lib_name)
        except ImportError:
            print(f"✗ 未找到库: {lib_name}")
    
    if not available_libs:
        print("\n没有找到可用的LevelDB库")
        print("建议安装: pip install plyvel 或 pip install leveldb")
    else:
        print(f"\n可用的LevelDB库: {', '.join(available_libs)}")
    
    return available_libs

def try_use_plyvel():
    """尝试使用plyvel库（如果可用）"""
    try:
        import plyvel
        print("\n" + "=" * 80)
        print("使用plyvel库读取LevelDB数据库")
        print("=" * 80)
        
        # 尝试打开数据库
        try:
            db = plyvel.DB(SESSION_STORAGE_PATH, create_if_missing=False)
            print("成功打开LevelDB数据库")
            
            # 迭代所有键值对
            print("\n数据库中的键值对:")
            print("-" * 40)
            count = 0
            for key, value in db:
                count += 1
                # 尝试解码键和值
                try:
                    key_str = key.decode('utf-8', errors='replace')
                except:
                    key_str = key.hex()
                
                try:
                    value_str = value.decode('utf-8', errors='replace')
                except:
                    value_str = value.hex()
                
                # 只显示前100个字符
                print(f"\n键 [{count}]: {key_str[:100]}")
                print(f"值 [{count}]: {value_str[:200]}")
                
                # 限制显示数量
                if count >= 50:
                    print(f"\n... 只显示前50个键值对，总共有更多...")
                    break
            
            db.close()
            print(f"\n总共找到 {count} 个键值对")
            
        except Exception as e:
            print(f"打开数据库失败: {e}")
            print("这可能是因为数据库正在被TRAE使用，或者不是一个有效的LevelDB数据库")
            
    except ImportError:
        print("plyvel库未安装，跳过")

def main():
    """主函数"""
    print("=" * 80)
    print("TRAE Session Storage 分析工具")
    print("=" * 80)
    print(f"运行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # 1. 列出所有文件
    list_session_storage_files()
    
    # 2. 检查LevelDB库
    available_libs = check_for_leveldb_library()
    
    # 3. 尝试读取.log文件
    try_read_log_files()
    
    # 4. 尝试读取.ldb文件
    try_read_ldb_files()
    
    # 5. 如果有可用的库，尝试使用
    if 'plyvel' in available_libs:
        try_use_plyvel()
    
    print("\n" + "=" * 80)
    print("分析完成")
    print("=" * 80)
    print("\n注意:")
    print("1. LevelDB文件是二进制格式，直接读取可能无法获取有意义的信息")
    print("2. SessionID可能存储在这些数据库中，但需要特定的解析方法")
    print("3. 如果TRAE正在运行，这些数据库文件可能被锁定")
    print("4. 建议安装plyvel库来更有效地读取LevelDB数据库: pip install plyvel")

if __name__ == "__main__":
    main()
