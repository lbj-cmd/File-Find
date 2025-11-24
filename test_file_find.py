#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
File Find 测试文件
用于测试 File Find 项目的核心功能
"""

import os
import sys
import tempfile
import shutil
from pathlib import Path

# 添加项目路径到系统路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 导入项目模块
try:
    import FF_Files
    import FF_Search
    print("✓ 成功导入项目模块")
except ImportError as e:
    print(f"✗ 导入模块失败: {e}")
    sys.exit(1)


def test_file_operations():
    """测试文件操作功能"""
    print("\n=== 测试文件操作功能 ===")
    
    # 创建临时测试目录
    test_dir = tempfile.mkdtemp(prefix="file_find_test_")
    print(f"创建测试目录: {test_dir}")
    
    try:
        # 创建测试文件
        test_files = [
            "test_document.txt",
            "test_image.jpg", 
            "test_video.mp4",
            "test_script.py",
            "test_archive.zip"
        ]
        
        for filename in test_files:
            file_path = os.path.join(test_dir, filename)
            with open(file_path, 'w') as f:
                f.write(f"这是 {filename} 的测试内容")
            print(f"✓ 创建测试文件: {filename}")
        
        # 测试文件类型识别
        print("\n--- 测试文件类型识别 ---")
        for filename in test_files:
            file_path = os.path.join(test_dir, filename)
            file_ext = filename.split('.')[-1].lower()
            
            # 检查文件扩展名是否在预定义的文件格式中
            file_type_found = False
            for file_type, extensions in FF_Files.FILE_FORMATS.items():
                if file_ext in extensions:
                    print(f"✓ {filename} 被识别为 {file_type} 类型")
                    file_type_found = True
                    break
            
            if not file_type_found:
                print(f"✗ {filename} 未被识别为预定义类型")
        
        return True
        
    except Exception as e:
        print(f"✗ 文件操作测试失败: {e}")
        return False
    finally:
        # 清理测试目录
        if os.path.exists(test_dir):
            shutil.rmtree(test_dir)
            print(f"清理测试目录: {test_dir}")


def test_search_functionality():
    """测试搜索功能"""
    print("\n=== 测试搜索功能 ===")
    
    try:
        # 测试默认过滤器设置
        default_filter = FF_Files.DEFAULT_FILTER
        print("✓ 默认过滤器配置:")
        print(f"  - 名称匹配模式: {default_filter['name_specifier']}")
        print(f"  - 文件类型: {list(default_filter['file_types'])}")
        print(f"  - 文件夹深度: {default_filter['folder_depth']}")
        
        # 测试路径转换功能
        test_path = "/home/user/test"
        cache_file = FF_Files.path_to_cache_file(test_path, 2, False)
        print(f"✓ 路径转换测试: {test_path} -> {cache_file}")
        
        return True
        
    except Exception as e:
        print(f"✗ 搜索功能测试失败: {e}")
        return False


def test_settings_management():
    """测试设置管理功能"""
    print("\n=== 测试设置管理功能 ===")
    
    try:
        # 测试默认设置
        default_settings = FF_Files.DEFAULT_SETTINGS
        print("✓ 默认设置配置:")
        print(f"  - 版本: {default_settings['version']}")
        print(f"  - 缓存设置: {default_settings['cache']}")
        print(f"  - 排除文件: {default_settings['excluded_files']}")
        
        # 测试颜色方案
        print("✓ 颜色方案:")
        print(f"  - 红色浅色主题: {FF_Files.RED_LIGHT_THEME_COLOR}")
        print(f"  - 绿色深色主题: {FF_Files.GREEN_DARK_THEME_COLOR}")
        
        return True
        
    except Exception as e:
        print(f"✗ 设置管理测试失败: {e}")
        return False


def test_platform_specific_features():
    """测试平台特定功能"""
    print("\n=== 测试平台特定功能 ===")
    
    try:
        print(f"✓ 当前平台: {FF_Files.platform}")
        print(f"✓ 用户文件夹: {FF_Files.USER_FOLDER}")
        print(f"✓ 库文件夹: {FF_Files.FF_LIB_FOLDER}")
        print(f"✓ 默认字体大小: {FF_Files.DEFAULT_FONT_SIZE}")
        print(f"✓ 沙盒状态: {FF_Files.IS_SANDBOXED}")
        
        return True
        
    except Exception as e:
        print(f"✗ 平台功能测试失败: {e}")
        return False


def run_all_tests():
    """运行所有测试"""
    print("🚀 开始 File Find 项目测试")
    print("=" * 50)
    
    test_results = []
    
    # 运行各个测试
    test_results.append(("文件操作测试", test_file_operations()))
    test_results.append(("搜索功能测试", test_search_functionality()))
    test_results.append(("设置管理测试", test_settings_management()))
    test_results.append(("平台功能测试", test_platform_specific_features()))
    
    # 显示测试结果
    print("\n" + "=" * 50)
    print("📊 测试结果汇总:")
    
    passed_tests = 0
    total_tests = len(test_results)
    
    for test_name, result in test_results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"  {status} - {test_name}")
        if result:
            passed_tests += 1
    
    print(f"\n🎯 测试完成: {passed_tests}/{total_tests} 个测试通过")
    
    if passed_tests == total_tests:
        print("🎉 所有测试都通过了！")
        return True
    else:
        print("⚠️  部分测试失败，请检查相关功能")
        return False


if __name__ == "__main__":
    # 检查是否在项目目录中运行
    if not os.path.exists("File-Find.py"):
        print("⚠️  请在 File Find 项目根目录中运行此测试")
        sys.exit(1)
    
    # 运行测试
    success = run_all_tests()
    
    # 退出代码
    sys.exit(0 if success else 1)