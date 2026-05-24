# Excel 转 JSON 工具

将 Excel 族文件（csv/xls/xlsx/xlsm）按规则批量转换为 JSON 。

## 转换规则

参考了Luban的部分配置规则，
基于 Excel 第一列（A 列）的标记行定义数据映射：

| 标记 | 作用 |
|------|------|
| `##key` | 定义各列的 JSON key 名称 |
| `##type` | 定义 key 值类型：`int/float/number`：数字；`string`：字符串；`bool`：bool；`struct`：嵌套对象 |
| `##` | 注释行，不录入 JSON |

- `bool`：`1/true/yes` → `true`，`0/false/no` → `false`，其余 → `null`
- `struct`：嵌套对象，需在下方补充子 `##key`/`##type` 定义
- 空单元格 → `null`，无类型定义 → 默认 `string`
  

示例见 [SampleExcel.xlsx](TestSample/SampleExcel.xlsx) → [SampleJSON.json](TestSample/SampleJSON.json)。

## 导出路径
会以Excel文件的文件结构将JSON文件导出在指定的目录下。
- 若Excel文件中仅有一页有效数据，导出时会以Excel文件名称命名JSON文件。  
- 若Excel文件中含有多页有效数据，导出时会以Excel文件名称命名文件夹，并在文件夹内以页签名称命名JSON文件。

## 安装包
仅提供Windows平台的安装包，其他平台请自行打包


## 许可

MIT
