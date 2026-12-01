# 光譜數據處理工具

**網站與使用說明：** https://meng0325meng.github.io/spectroscopy-data-processor/

本儲存庫提供最新的數據處理程式與可解壓縮使用的完整包。

## 快速使用

1. 從 [網站下載頁](https://meng0325meng.github.io/spectroscopy-data-processor/) 或 [GitHub 直接下載](https://raw.githubusercontent.com/Meng0325Meng/spectroscopy-data-processor/main/%E6%95%B8%E6%93%9A%E8%99%95%E7%90%86_%E4%BF%AE%E6%94%B9%E7%89%88_%E5%AE%8C%E6%95%B4%E5%8C%85.zip) 下載完整包並解壓縮。
2. 保留整個 `數據處理_修改版` 資料夾與 `_internal` 子資料夾。
3. 確認電腦已安裝 OriginPro，再執行 `數據處理_修改版.exe`。
4. 在主畫面選擇是否挑出指定波長數據、是否繪製極座標圖，再依提示選取 TXT 檔和輸入波長。

請依實際量測角度間隔與資料排列方式選取完整 TXT 檔案。程式的極座標輸出依目前設定整理；若量測間隔不同，圖表格式可能需要配合調整。詳細流程和問題排除請參閱網站。

極座標圖標題會以英文標示磁場狀態。
極座標圖中的英文與數字使用 Times New Roman 字體。

Python 原始碼：`數據處理_修改版.py`

## 問題回報與建議

若發現程式問題或有改進建議，請到 [GitHub 問題回報頁](https://github.com/Meng0325Meng/spectroscopy-data-processor/issues/new/choose) 提交，並附上 Windows/OriginPro 版本、重現步驟和錯誤截圖。回報內容會公開顯示，請勿附上個人資料或未公開的實驗數據。
