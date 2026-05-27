# 輕鬆2006原味版 — fcitx5 輸入法模組

基於 fcitx5-table 架構的輕鬆輸入法，提供「輕鬆2006原味版」輸入法。

## 安裝

```bash
sudo ./deploy.sh
```

執行後會自動：
- 複製 `ez75table.so` 到 fcitx5 addon 目錄
- 複製設定檔與字典檔
- 安裝 icons
- 重啟 fcitx5

安裝完成後，在 fcitx5 設定中新增「輕鬆2006原味版」即可使用。

## 目錄結構

```
├── deploy.sh               # 安裝腳本
├── ez75.conf               # 輸入法設定
├── ez75table.conf          # addon 設定
├── ez75table.so            # 輸入法 engine plugin
├── ez75-ov-ori.main.dict   # 字典檔
├── icons/                  # 輸入法圖示
├── src/                    # 原始碼 (C++)
│   ├── ezengine.cpp/h
│   └── ezstate.cpp/h
└── backup/                 # 安裝時自動備份舊檔案
```

## 原始碼編譯

原始碼在 `src/` 目錄，為 fcitx5 addon plugin，需搭配 fcitx5 開發套件編譯。

## License

GNU General Public License v3.0
