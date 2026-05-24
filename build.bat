@echo off
chcp 65001 >nul
echo ========================================
echo  Excel 转 JSON 工具 — 打包脚本
echo ========================================
echo.

pyinstaller --onedir ^
    --name "Excel2Json" ^
    --windowed ^
    --hidden-import openpyxl ^
    --hidden-import xlrd ^
    --hidden-import PySide6 ^
    main.py

echo.
echo 打包完成！输出目录：dist\Excel2Json\
echo 将 Excel2Json 文件夹压缩后即可分发。
pause
