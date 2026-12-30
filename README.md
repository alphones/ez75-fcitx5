# 輕鬆輸入法2027（v1.1.1）— fcitx5 輸入法模組

輕鬆輸入法2027 Linux / Fcitx 5 版，功能與 [`ez75-windows` v1.1.1](https://github.com/alphones/ez75-windows) 完整對齊：

- **雙輸入模式（`fcitx5-configtool` 可即時切換）**：
  - **無空白連續流模式（`ContinuousStream`，預設）**：離線台灣繁中 `K=8` Beam Viterbi 整句自動猜字（`ez75-lm.ezlm`），免按空白直接連打整句；常駐精簡橫排候選條（最多 5 項，不搶佔 `0–9` 數字字根鍵），支援高速尾詞糾錯、段落鎖定與超過 24 字自動將首段上屏
  - **經典逐字詞模式（`Off`）**：保留原裝輕鬆碼表習慣與字頻順序（`\`+`Space` →「的」、`,bj` / `om,j` 縮寫詞、`om,j2` 動態以詞定字、`gr` / `\5k6` →「喆」等 75 個 Big5 缺字）
- **單一統一合成詞庫（`ez75-main.ezdict` v2）**：以 `FULL_CODE_BIT` 嚴格隔離全碼連續流詞條與經典 3／4 碼首碼縮寫詞，採 POSIX `mmap` 零拷貝映射載入，**不再依賴 LibIME / Boost**
- **動態學詞與個人化**：MRU 最近優先／詞頻優先／關閉、Bigram 上下文關聯排序、自動學習連續輸入的 2–4 字新詞，資料批次原子寫入 `~/.local/share/fcitx5/table/ez75-learning.tsv`（跨平台 `U`/`B`/`P` TSV 格式相容）
- **臨時英文混打與注音反查**：大寫字母 `A–Z` 啟動臨時英文模式（`GitHub` / `VSCode` 等免切中英）；`\` + 大千注音鍵碼進行單字反查（`ez75-zhuyin.ezdict`，延遲載入）；保留單鍵 `\` →「的」與 `\\` →「＼」
- **現代與經典全形標點**：連續流支援 `Ctrl+,`（`，`）、`Ctrl+.`（`。`）、`Ctrl+;`（`；`）、`Ctrl+'`（`、`）與句尾 `!`（`！`）、`?`（`？`）自動整句上屏；恢復 `...`（`…`）、`---`（`—`）、`()`（`（）`）、`[]`（`「」`）、`[[]]`（`『』`）、`<<>>`（`《》`）、`<>`（`〈〉`）
- **11 項可組態設定**（`fcitx5-configtool` 內調整）：輸入模式、每頁候選字數、頂字上屏、動態學詞模式、上下文關聯排序、自動學新詞與門檻、臨時英文混打、字根反查提示、即時候選預覽、無符合提示

## 快捷鍵一覽（連續流模式）

| 按鍵 | 動作 |
| :--- | :--- |
| `Space` | 一鍵輪換目前段落候選並鎖定（重複按依序循環） |
| `Down` | 展開完整直排多頁候選窗（含替代切詞長度） |
| `Left` / `Right` / `Tab` / `Shift+Tab` | 在段落間移動目標游標 |
| `Alt+1..5`（橫排條）／`Alt+1..9/0`（直排窗） | 直接鎖定對應候選（非組字期間或超出候選數時交還應用程式） |
| `0–9` | 未開直排窗時維持為輕鬆法字根；展開直排窗後可直接選字 |
| `Ctrl+,` / `Ctrl+.` / `Ctrl+;` / `Ctrl+'` | 自動將整句連同全形標點（`，`/`。`/`；`/`、`）上屏（僅連續流攔截） |
| `!` / `?` | 句尾自動將整句連同 `！` / `？` 上屏 |
| `Enter` / `Escape` | 整句上屏並觸發學習／取消組字 |

## 安裝

```bash
sudo ./deploy.sh
```

執行後會自動：
- 備份舊版檔案（含 v1.0 退役字典）至 `backup/`
- 複製 `ez75table.so`、設定檔、`ez75-main.ezdict`、`ez75-zhuyin.ezdict`、`ez75-lm.ezlm`、`ezphrase.txt`、`NOTICE.md`
- 安裝 icons 並重啟 fcitx5

安裝完成後，在 fcitx5 設定中新增「輕鬆輸入法2027」即可使用。

### 移除安裝

```bash
sudo ./uninstall.sh
```

移除後會保留個人學詞資料（`~/.local/share/fcitx5/table/ez75-learning.tsv`）。

> 📘 **完整教學與設定圖解**：請參閱 [docs/USER_GUIDE.md](docs/USER_GUIDE.md)。

## 目錄結構

```
├── CMakeLists.txt          # CMake 建置設定（無 LibIME / Boost 依賴）
├── deploy.sh               # 安裝腳本
├── uninstall.sh            # 移除腳本
├── ez75.conf               # 輸入法設定
├── ez75table.conf          # addon 設定（v1.1.1）
├── ez75table.so            # 輸入法 engine plugin（編譯產物）
├── ez75-main.ezdict        # 統一合成主字典 v2（FULL_CODE_BIT 隔離）
├── ez75-zhuyin.ezdict      # 單字注音反查字典 v2（37,565 筆）
├── ez75-lm.ezlm            # 離線台灣繁中語言模型
├── ezphrase.txt            # 《輕鬆資訊「輕鬆輸入法大詞庫」公眾授權書》v1.0 原文（禁止修改）
├── NOTICE.md               # 原著作權聲明、修改歷程、第三方來源與非官方聲明
├── LICENSE                 # GNU General Public License v3.0
├── data/
│   ├── ez75-chars.txt.gz   # 純 1–2 碼單字表（14,393 配對 / 13,007 漢字，含 Big5 缺字）
│   ├── ez75-lm.txt.gz      # 離線語言模型來源（152,168 Unigram + 80,000 Bigram）
│   ├── ez75-zhuyin.txt.gz  # 注音反查來源（37,565 筆，含 75 個 Big5 缺字對照）
│   ├── ez75-modern-extra.txt # 台灣現代詞彙、現行行政區與標點補充表
│   └── ez75-big5-extra.txt # 台灣常見 Big5 缺字精選增補表（75 字，含「喆」）
├── scripts/
│   ├── build_ezsynth.py    # 合成 ez75-main.ezdict v2
│   ├── build_ezlm.py       # 編譯 ez75-lm.ezlm
│   ├── build_ezdict.py     # 編譯 ez75-zhuyin.ezdict v2
│   └── package_release.sh  # 打包精簡版 .tar.gz 發佈壓縮包與 SHA256 校驗檔
├── src/                    # 原始碼 (C++17)
│   ├── ezconfig.h          # fcitx5 11 項設定定義（含雙模式切換）
│   ├── ezengine.cpp/h      # addon 引擎、共享 mmap 資源與學詞存檔
│   ├── ezstate.cpp/h       # fcitx5 狀態轉接、修飾鍵安全處理與分段/橫排 UI 渲染
│   ├── ezengine_core.cpp/h # 跨平台雙模式狀態機（含 initShared）
│   ├── ezdecoder.cpp/h     # K=8 Beam Viterbi 連續流解碼器
│   ├── ezdict.cpp/h        # POSIX mmap 字典 v1/v2
│   ├── ezlm.cpp/h          # POSIX mmap 離線語言模型
│   ├── ezlearning.cpp/h    # MRU/詞頻/Bigram/自動學新詞邏輯
│   └── ezradical.cpp/h     # 字根表、注音反查提示與臨時英文判斷
├── tests/
│   ├── test_learning.cpp   # 動態學詞排序、Bigram 與自動學詞單元測試
│   ├── test_radical.cpp    # 字根對照、反查提示與臨時英文單元測試
│   ├── test_dict.cpp       # 字典 v2、FULL_CODE_BIT 隔離與缺字測試
│   ├── test_lm.cpp         # 離線語言模型查詢與延遲測試
│   └── test_sentence.cpp   # 雙模式隔離與 30 句連續流基準測試
└── icons/                  # 輸入法圖示
```

## 原始碼編譯

安裝編譯相依套件（Ubuntu / Linux Mint）：

```bash
sudo apt install cmake libfcitx5core-dev python3
```

編譯並執行全部 5 項單元測試（自動建置 `ez75-main.ezdict`、`ez75-zhuyin.ezdict`、`ez75-lm.ezlm`）：

```bash
cmake -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build -j
ctest --test-dir build --output-on-failure
strip --strip-unneeded build/ez75table.so
cp build/ez75table.so build/ez75-main.ezdict build/ez75-zhuyin.ezdict build/ez75-lm.ezlm .
```

## 打包發佈檔

```bash
./scripts/package_release.sh
# 產出 dist/ez75-fcitx5-v1.1.1-linux-x86_64.tar.gz 與 .sha256
```

下載發佈檔的用戶可用以下指令校驗並安裝：

```bash
sha256sum -c ez75-fcitx5-v1.1.1-linux-x86_64.tar.gz.sha256
tar -xzf ez75-fcitx5-v1.1.1-linux-x86_64.tar.gz
cd ez75-fcitx5-v1.1.1-linux-x86_64
sudo ./deploy.sh
```

## License

- **程式碼、腳本與文件**：GNU General Public License v3.0（詳見 [LICENSE](LICENSE)）
- **輕鬆輸入法詞庫**（`data/ez75-chars.txt.gz`、`ez75-main.ezdict`）：依《輕鬆資訊「輕鬆輸入法大詞庫」公眾授權書》v1.0（原封不動收錄於 [ezphrase.txt](ezphrase.txt)）及 GNU GPL v2 或更新版本（GPL v3.0）授權使用與散布。詞庫來源、修改日期、詳細變更紀錄與責任自負聲明請參閱 [NOTICE.md](NOTICE.md)。
- **獨立附加檔案與第三方資料**：
  - `data/ez75-modern-extra.txt`、`data/ez75-big5-extra.txt`：本專案增補之現代詞彙、標點與 75 個 Big5 缺字表（GPL v3.0）
  - `data/ez75-zhuyin.txt.gz`（`ez75-zhuyin.ezdict`）：由 `libchewing`（LGPL-2.1-or-later）產生之獨立注音反查字典
  - `data/ez75-lm.txt.gz`（`ez75-lm.ezlm`）：源自 `openvanilla/McBopomofo`（MIT License）與 `rime/rime-essay`（LGPL-3.0）之獨立統計語言模型
- **非官方聲明**：本專案（輕鬆輸入法2027／`ez75-fcitx5`）為社群開源衍生實作，**與輕鬆資訊企業社官方商業產品無關**。
