# 輕鬆輸入法2027 — fcitx5 輸入法模組

基於 fcitx5-table 架構的輕鬆輸入法，提供「輕鬆輸入法2027」輸入法，支援：
- 動態學詞排序（MRU 最近優先／詞頻優先／關閉）與上下文關聯排序（Bigram），資料批次原子寫入 `~/.local/share/fcitx5/table/ez75-learning.tsv`（相容舊版 `ez75-ov-ori.user.dict` 與 Phase 1 四欄格式），鍵盤與滑鼠選字同步觸發學習
- 自動學習連續輸入的 2–4 字中文新詞（依輕鬆詞組規則自動產碼，達觸發門檻即寫入詞庫並在重啟後自動載入）
- 恢復原裝輕鬆字頻排序，支援大寫字母臨時英文混打模式（`GitHub` / `VSCode` 等不需切中英）與可選式精簡字根反查提示（`Off` 預設／`ReverseLookup`／`Always`）
- **高效能與極致精簡**：主字典 **4.6 MB（265,811 筆）**（動態以詞定字取代靜態冗餘展開，並清除 179 筆孤兒尾碼切字）、`ez75table.so` 預設 `Release` + 隱藏符號最佳化（**228 KB**）、兩層零配置學詞雜湊表、延遲載入注音反查字典與單次合併 UI 重繪
- 可組態設定面板（`fcitx5-configtool` 內可調整每頁候選字數、頂字上屏、動態學詞模式、上下文關聯排序、自動學新詞與門檻、臨時英文混打、字根反查提示、即時候選預覽、無符合提示）
- 選字狀態支援方向鍵／`Tab` 移動候選、`PageUp`／`PageDown`／`Space` 循環翻頁，與續打字根自動頂字上屏
- `tw(indigenous)` 鍵盤配置撇號正規化與快捷鍵修飾鍵過濾

## 安裝

```bash
sudo ./deploy.sh
```

執行後會自動：
- 複製 `ez75table.so` 到 fcitx5 addon 目錄
- 複製設定檔與字典檔
- 安裝 icons
- 備份舊檔案至 `backup/`（已加入 `.gitignore`）
- 重啟 fcitx5

安裝完成後，在 fcitx5 設定中新增「輕鬆輸入法2027」即可使用。

### 移除安裝

```bash
sudo ./uninstall.sh
```

移除後會保留個人學詞資料（`~/.local/share/fcitx5/table/`）。

> 📘 **完整教學與設定圖解**：請參閱 [docs/USER_GUIDE.md](docs/USER_GUIDE.md)（含鍵盤字根總覽、取碼規則、10 項設定面板說明、左 Shift 切換與放大候選字體教學）。

## 目錄結構

```
├── CMakeLists.txt          # CMake 建置設定
├── deploy.sh               # 安裝腳本
├── uninstall.sh            # 移除腳本
├── ez75.conf               # 輸入法設定
├── ez75table.conf          # addon 設定
├── ez75table.so            # 輸入法 engine plugin（編譯產物）
├── ez75-ov-ori.main.dict   # 主字典檔
├── ez75-zhuyin.dict        # 單字注音反查字典（詞音模式 \ + 注音）
├── ez75-merged.txt.gz      # 清理後的合併字典來源檔（壓縮）
├── ez75-modern-extra.txt   # 台灣現代詞彙、現行行政區與標點補充表
├── scripts/
│   ├── build_dict.py       # 清理雜訊、自動產碼並編譯 main.dict
│   ├── build_zhuyin_dict.py # 由 libchewing3 產生單字注音反查字典
│   └── package_release.sh  # 打包精簡版 .tar.gz 發佈壓縮包與 SHA256 校驗檔
├── icons/                  # 輸入法圖示
├── src/                    # 原始碼 (C++)
│   ├── ezconfig.h          # fcitx5 設定定義
│   ├── ezengine.cpp/h      # addon 引擎、設定與學詞存檔
│   ├── ezlearning.cpp/h    # MRU/詞頻/Bigram/自動學新詞邏輯（純 C++）
│   ├── ezradical.cpp/h     # 字根表、反查提示與臨時英文判斷（純 C++）
│   └── ezstate.cpp/h       # 輸入狀態機與候選導航
├── tests/
│   ├── test_learning.cpp   # 動態學詞排序、Bigram 與自動學詞單元測試
│   └── test_radical.cpp    # 字根對照、反查提示與臨時英文單元測試
└── backup/                 # 安裝時自動備份舊檔案（不納入版本控制）
```

## 原始碼編譯

先安裝編譯相依套件（Ubuntu / Linux Mint）：

```bash
sudo apt install cmake libboost-dev libfcitx5core-dev libimecore-dev libimetable-dev
```

接著使用 CMake 編譯並更新 `ez75table.so`：

```bash
cmake -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build
ctest --test-dir build --output-on-failure
strip --strip-unneeded build/ez75table.so
cp build/ez75table.so .
```

## 重建字典檔

編輯 `ez75-modern-extra.txt` 後，執行腳本清理雜訊、自動產碼並重新編譯 `ez75-ov-ori.main.dict`：

```bash
python3 scripts/build_dict.py
```

## 打包發佈檔

執行打包腳本可產出只包含執行期必要檔案與文件（排除影片與開發中繼檔）的 `.tar.gz` 壓縮包與 `.sha256` 校驗檔，輸出位置為 `dist/`：

```bash
# 預設讀取 CMakeLists.txt 的版本編號（例如 dist/ez75-fcitx5-v1.0.0-linux-x86_64.tar.gz）
./scripts/package_release.sh

# 或自訂版本編號
./scripts/package_release.sh 2027.1.0
```

下載發佈檔的用戶可用以下指令校驗並安裝：

```bash
sha256sum -c ez75-fcitx5-v1.0.0-linux-x86_64.tar.gz.sha256
tar -xzf ez75-fcitx5-v1.0.0-linux-x86_64.tar.gz
cd ez75-fcitx5-v1.0.0-linux-x86_64
sudo ./deploy.sh
```

## License

- **程式碼、腳本與文件**：GNU General Public License v3.0（詳見 [LICENSE](LICENSE)）
- **輕鬆輸入法詞庫**（`ez75-merged.txt.gz`、`ez75-ov-ori.main.dict`）：依《輕鬆資訊「輕鬆輸入法大詞庫」公眾授權書》v1.0（原封不動收錄於 [ezphrase.txt](ezphrase.txt)）及 GNU GPL v2 或更新版本（GPL v3.0）授權使用與散布。詞庫來源、修改日期與詳細變更紀錄請參閱 [DICT_NOTICE.md](DICT_NOTICE.md)。
- **獨立附加檔案**：
  - `ez75-modern-extra.txt`：本專案新增之現代詞彙與標點補充表（GPL v3.0）
  - `ez75-zhuyin.dict`：由 `libchewing3` 產生之單字注音反查字典（獨立來源）
