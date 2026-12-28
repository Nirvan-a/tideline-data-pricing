# 交付文件的直接读取索引（便于不解压预检）

完整、可直接运行和复测的交付仍为前一版本中固定的 `DataPricing-9197.zip`，SHA-256：
`dafbb692802149cd34346eedadbc14bb850344803f7acf6ac226967a2f2b090b`。
原始交付每个文件内容均保持不变；为了便于不会打开 ZIP 的自动检查器或人工审阅，仓库另外直接提供原始文件的逐字节镜像。请以 ZIP 内准确目录结构运行测试；直接镜像用于阅览，不要求在根目录单独运行 test_e2e.py。

| ZIP 内相对路径（DataPricing/） | 仓库直接文件 |
|---|---|
| 01-模拟委托.md | 01-模拟委托.md |
| 02-运行与来源.md | 02-运行与来源.md |
| 03-验收表.md | 03-验收表.md |
| README.md | README.md |
| tariffs.json | tariffs.json |
| index.html | index.html |
| evidence.txt | evidence.txt |
| assets/brief.svg | brief.svg |
| tests/test_e2e.py | test_e2e.py |
| evidence/desktop.png | desktop.png |
| evidence/mobile.png | mobile.png |
| evidence/print.pdf | print.pdf |

下载完整 ZIP 后解压进入 DataPricing/，直接双击 index.html；复测参照 evidence.txt。数字、源码、说明、图片和测试记录与原交付包内同名文件一致。
