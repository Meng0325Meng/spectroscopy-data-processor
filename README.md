# 光譜數據處理工具

**網站與使用說明：** https://meng0325meng.github.io/spectroscopy-data-processor/

本儲存庫提供最新的數據處理程式與可解壓縮使用的完整包。

## 快速使用

1. 從 [網站下載頁](https://meng0325meng.github.io/spectroscopy-data-processor/) 或 [GitHub Releases](https://github.com/Meng0325Meng/spectroscopy-data-processor/releases/latest) 下載完整包並解壓縮。
2. 保留整個 `數據處理_修改版` 資料夾與 `_internal` 子資料夾。
3. 確認電腦已安裝 OriginPro，再執行 `數據處理_修改版.exe`。
4. 在主畫面選擇是否挑出指定波長數據、是否繪製極座標圖，再依提示選取 TXT 檔和輸入波長。

請依實際量測角度間隔與資料排列方式選取完整 TXT 檔案。程式的極座標輸出依目前設定整理；若量測間隔不同，圖表格式可能需要配合調整。詳細流程和問題排除請參閱網站。

極座標圖標題會以英文標示磁場狀態。

Python 原始碼：`數據處理_修改版.py`
