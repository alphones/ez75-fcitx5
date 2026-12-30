# HANDOFF — 輕鬆輸入法 2027（ez75-fcitx5）

本文件提供跨主機（特別是 **macOS 移植**）接手本專案的完整上下文、架構重點、不可破壞的設計決策與建置驗證步驟。

---

## 1. 專案概況與目前狀態

- **Repository**：`https://github.com/alphones/ez75-fcitx5`（public）
- **目前分支**：僅保留 `main`（舊分支 `ez75-2017-phrase` 與 `master` 已合併並刪除）
- **基準 Commit**：`24d5f02`（`Add 1080p promo and tutorial videos and generator scripts`）
- **顯示名稱**：**輕鬆輸入法2027**（`ez75.conf` / `ez75table.conf`；內部 ID 固定保留 `ez75` / `ez75table`，請勿更改以免破壞既有使用者設定與學詞路徑）
- **使用者習慣與協作原則**：
  - 全程以**繁體中文（zh-TW）**回覆，簡潔務實。
  - Linux 主機上 `sudo ./deploy.sh` 需要互動密碼，Agent **不可**直接執行互動式 `sudo`，請提示使用者自行執行。
  - 每次修改 C++ 或字典後，務必編譯、`ctest` 通過，並檢查匯出符號 `fcitx_addon_factory_instance`。

---

## 2. 近期演進摘要（`2f139ef` → `24d5f02`）

| Commit | 摘要 |
| :--- | :--- |
| `fbf46ea` | 修復 `deploy.sh` 在全新 fcitx5 環境建立目錄與動態轉發 Wayland/X11/DBus 環境變數 |
| `7d7a5d5` / `5bb125b` | 清理 1,817 筆雜訊／過時條目、補齊台灣現代詞庫、將 `~` 加入 `KeyCode` 與快捷鍵修飾鍵過濾 |
| `fa94959` | **Phase 1**：`EzConfig` 設定面板、`EzLearningStore`（MRU/Frequency/Off + 批次原子 TSV）、頂字上屏、游標與翻頁導航、單元測試 |
| `2c8cfba` | **Phase 2**：Bigram 上下文關聯排序、2–4 字純中文自動學新詞（`U`/`B`/`P` TSV 格式，向下相容 Phase 1） |
| `0b1002c` | **Phase 3**：自 `b58f41c:ez75-ov-ori.main.dict` 還原 20,990 組原裝字頻順序、大寫字母臨時英文混打、字根反查提示 |
| `0745413` | 顯示名稱更名為「輕鬆輸入法2027」 |
| `ccea285` | `EzLearningStore::sortCandidates()` 依詞條去重（解決舊版 `user.dict` + `main.dict` 重複候選字） |
| `f9dbe25` | 製作圖文版用戶指南 `docs/USER_GUIDE.md` 與 4 張圖解 PNG（`docs/images/`） |
| `87887ef` | 新增單字 `\` 注音反查字典 `ez75-zhuyin.dict`（37,419 筆，覆蓋 99.9% 字庫）與大千式注音 preedit（`詞音：ㄉㄧㄢˋ`） |
| `031a2ac` | **Phase 4 優化**：移除 488,304 筆冗餘靜態以詞定字條目並改為動態 fallback；CMake 預設 `Release` + hidden visibility + strip；兩層零配置學詞雜湊表（上限 10k unigram / 20k bigram）；延遲載入 `ez75-zhuyin.dict`；單次合併 UI 重繪；測試目標加 `-UNDEBUG` |
| `c9bd283` | 精準移除 179 筆孤兒 `len 4–6` 尾碼切字（保留 27 筆 `len=3` 符號碼與 2,338 筆 `/` 筆劃碼）；`ShowRadicalHint` 改為 `RadicalHintMode` 三段選單且預設 `Off`；移除 `\` 單字內嵌 `[code]` 並精簡底部提示格式（單字 `雨Ｌ 6'`、詞組 `電6' 腦bw`） |
| `24d5f02` | 新增兩支 1080p 繁中影片（`videos/ez75-2027-promo.mp4`、`videos/ez75-2027-tutorial.mp4`）與純 Python + Cairo/PIL + GStreamer 產生腳本 |
| 2026-12-30 | 反向同步 `ez75-windows` `v1.0.1`：統一 `ezphrase.txt`（一字未改）、新增 `NOTICE.md`、`ez75-merged.txt.gz` 檔頭補 `#` 修改聲明、整合 `ez75-big5-extra.txt`（75 個台灣常見 Big5 缺字，含「喆」；主字典 `265,906` 筆／單漢字 `13,152`、注音字典 `37,565` 筆） |
| 2026-12-31 | **v1.1.1 完整移植自 `ez75-windows`**：保留 `v1.0.1-classic` tag；改採純 C++17 `ez75::` 核心（`ezdict`/`ezlm`/`ezdecoder`/`ezengine_core` 支援 `initShared`）與 POSIX `mmap`（移除 LibIME / Boost 依賴）；統一合成 `ez75-main.ezdict` v2（`FULL_CODE_BIT` 隔離全碼長詞與經典縮寫）、`ez75-lm.ezlm`、`ez75-zhuyin.ezdict` v2；新增雙模式（`ContinuousStream` 預設 / `Off` 經典）、常駐橫排候選條、`Alt+1..5` 與 `Ctrl+,/./;/'` 安全修飾鍵攔截 |

---

## 3. 程式碼架構與關鍵檔案

### A. 純標準 C++17 核心（零框架依賴，100% 跨平台可復用）
- `src/ezlearning.h` / `src/ezlearning.cpp`：兩層雜湊學詞表、MRU/Frequency/Off 排序、Bigram 上下文排序、2–4 字自動學詞、候選去重、批次原子 TSV 讀寫、數量修剪上限。
- `src/ezradical.h` / `src/ezradical.cpp`：字根表（含 `~`）、大千式注音反查 preedit（`codeToZhuyin`）、臨時英文判斷、UTF-8 取字與動態以詞定字前綴（`utf8CharAt` / `phraseSlicePrefixes`）、精簡字根提示格式化（`formatRadicalHint`）。

### B. Fcitx 5 / LibIME 整合層
- `src/ezconfig.h`：全部 **10 項** `fcitx5-configtool` 設定選項與預設值：
  1. `PageSize`（int, 3–10，預設 `10`）
  2. `CommitOnNextCode`（bool，預設 `true`）
  3. `LearningMode`（`Off` / `MRU` / `Frequency`，預設 `MRU`）
  4. `LivePreview`（bool，預設 `false`）
  5. `ShowNoMatchHint`（bool，預設 `true`）
  6. `ContextRanking`（bool，預設 `true`）
  7. `AutoPhrase`（bool，預設 `true`）
  8. `AutoPhraseThreshold`（int, 2–5，預設 `2`）
  9. `TempEnglishMode`（bool，預設 `true`）
  10. `RadicalHintMode`（`Off` / `ReverseLookup` / `Always`，預設 `Off`）
- `src/ezengine.h` / `src/ezengine.cpp`：addon 生命週期、字典載入、設定同步、個人學詞檔（`~/.local/share/fcitx5/table/ez75-learning.tsv`）、延遲載入 `ez75-zhuyin.dict`。
- `src/ezstate.h` / `src/ezstate.cpp`：輸入狀態機（`IDLE` / `CODING` / `SHOWING` / `ENGLISH`）、動態以詞定字 fallback、候選導航、修飾鍵過濾、`tw(indigenous)` 撇號正規化。

### C. 字典、建構產物與腳本
| 檔案 | 規格 | 說明 |
| :--- | :--- | :--- |
| `ez75-merged.txt.gz` | 1.6 MB（265,967 筆） | 清理後的壓縮字典來源（保留原裝字頻順序） |
| `ez75-modern-extra.txt` | 2.5 KB（155 詞 / 193 筆） | 台灣現代詞彙、現行行政區與標點補充表 |
| `ez75-ov-ori.main.dict` | 4.6 MB（265,906 筆） | 編譯後主字典（含 75 個 Big5 缺字增補，單漢字 `13,152`） |
| `ez75-zhuyin.dict` | 550 KB（37,565 筆） | 單字 `\` 注音反查字典（含 75 個 Big5 缺字對照） |
| `ez75table.so` | 232 KB（Linux x86_64 stripped） | Linux 版 Fcitx 5 engine module |
| `scripts/build_dict.py` | Python 3 | 清理雜訊／孤兒切字、自動產碼並編譯 `main.dict` |
| `scripts/build_zhuyin_dict.py` | Python 3 | 由 `libchewing3` 產生 `ez75-zhuyin.dict` |
| `scripts/video_common.py` | Python 3 | 共用 Cairo/PIL 繪圖、鍵盤、純 stdlib 音效合成、GStreamer 編碼 |
| `scripts/generate_promo_video.py` | Python 3 | 產生 `videos/ez75-2027-promo.mp4`（48s，深色科技風） |
| `scripts/generate_tutorial_video.py` | Python 3 | 產生 `videos/ez75-2027-tutorial.mp4`（96s，淺色教學風） |

### D. 測試與文件
- `tests/test_learning.cpp`、`tests/test_radical.cpp`（CTest **2/2 通過**）
- `docs/USER_GUIDE.md`、`docs/images/{keyboard-layout,coding-rules,settings-guide,fcitx5-setup}.png`
- `videos/ez75-2027-promo.mp4`（10.3 MB）、`videos/ez75-2027-tutorial.mp4`（16.3 MB）

---

## 4. 建置、測試與部署指令（Linux 參考）

```bash
# 相依套件（Ubuntu / Linux Mint）
sudo apt install cmake libboost-dev libfcitx5core-dev libimecore-dev libimetable-dev

# 編譯與單元測試
cmake -B build && cmake --build build -j
ctest --test-dir build --output-on-failure

# 更新產物與確認匯出符號
cp build/ez75table.so . && strip --strip-unneeded ez75table.so
nm -D ez75table.so | grep fcitx_addon_factory_instance

# 部署至系統（需使用者互動輸入 sudo 密碼）
sudo ./deploy.sh
```

重建主字典（清理雜訊＋套用 `ez75-modern-extra.txt`）：
```bash
python3 scripts/build_dict.py
# 若確定要寫回 ez75-merged.txt.gz 再加 --update-source
```

---

## 5. 下一步接手重點：macOS 移植（`fcitx5-macos`）

使用者在交接前剛確認了跨平台移植可行性與 macOS 安裝方式，**目前尚未動手修改 macOS 相關檔案**。

### 推薦最小改動清單（讓同一份程式碼支援 Linux + macOS）

1. **將 `src/ezengine.cpp`（L28–36）改為動態尋找字典路徑**
   - 目前寫死了 `FCITX_INSTALL_PKGDATADIR`（`/usr/share/fcitx5`）。
   - 改用：
     ```cpp
     auto dictPath = StandardPath::global().locate(
         StandardPath::Type::PkgData, "table/ez75-ov-ori.main.dict");
     if (dictPath.empty()) {
         dictPath = stringutils::joinPath(
             FCITX_INSTALL_PKGDATADIR, "table", "ez75-ov-ori.main.dict");
     }
     ```
   - `ez75-zhuyin.dict` 同理改用 `StandardPath::global().locate(...)`。
   - 如此在 Linux 會找到 `/usr/share/fcitx5/table/`，在 macOS 會找到 `~/Library/fcitx5/share/fcitx5/table/`，在 Android 也能直接適用。

2. **調整 `CMakeLists.txt` 支援 macOS**
   - 對接 `fcitx-contrib/fcitx5-macos` prebuilt SDK（`Fcitx5Core`、`LibIMECore`、`LibIMETable`）。
   - 確認 macOS 下 module 輸出副檔名與 `ez75table.conf` 的 `Library=ez75table` 相符（通常為 `.so` 或 `.dylib`，需依 `fcitx5-macos` 的 loader 慣例驗證）。
   - 注意 Mach-O `@rpath` 相依路徑（必要時以 `install_name_tool` 修正）與架構（Apple Silicon `arm64` / Intel `x86_64`），並加上 ad-hoc 簽章 `codesign --force --sign -`。

3. **macOS 安裝與驗證路徑**
   - 安裝 `fcitx5-macos` 主程式至 `/Library/Input Methods/Fcitx5.app/`，於 macOS「系統設定 → 鍵盤 → 文字輸入 → 輸入方式」加入 Fcitx5。
   - 打包結構（可手動複製至 `~/Library/fcitx5/` 或打包 `.tar.bz2` 透過 Plugin Manager 手動安裝）：
     ```text
     ~/Library/fcitx5/
     ├── lib/fcitx5/ez75table.so       (macOS Mach-O)
     └── share/fcitx5/
         ├── addon/ez75table.conf
         ├── inputmethod/ez75.conf
         └── table/
             ├── ez75-ov-ori.main.dict
             └── ez75-zhuyin.dict
     ```
   - 解除 Gatekeeper 隔離：`xattr -cr ~/Library/fcitx5/`，重啟 Fcitx5。
   - 排錯日誌：`/tmp/Fcitx5.log` 或 Console.app 篩選 `FcitxLog`。
   - 學詞檔搬遷：Linux `~/.local/share/fcitx5/table/ez75-learning.tsv` 可直接複製到 macOS 對應 `~/Library/fcitx5/table/ez75-learning.tsv`。

4. **可選加值**
   - 新增 `.github/workflows/build-macos.yml`（自動編譯 `arm64` / `x86_64` 並輸出 `.tar.bz2` 供 Plugin Manager 安裝）。
   - 未來若需支援 **Windows（TSF）** 或 **iOS（Keyboard Extension）**，建議抽離純 C++17 `libezcore`（併入 `ezlearning` + `ezradical`、將 `EzState` 去框架化、並以輕量 `mmap` 排序索引取代 `libime::TableBasedDictionary`）。

---

## 6. 不可破壞的設計決策與已知注意事項

- **勿破壞原裝字頻順序**：不要把 `ez75-merged.txt.gz` 重新依 UTF-8 字典序排序（現有順序是自 `b58f41c:ez75-ov-ori.main.dict` 還原）。
- **勿誤刪 `/` 開頭筆劃碼與 3 碼符號碼**：字典中 `len >= 4` 且 `/` 開頭尾碼為數字的 **2,338 筆**（如 `/'a5 旨`）與 `len == 3` 的 **27 筆**（如 `->1`~`->9`、`m>1`~`m>9`、`/m2`）皆為正規編碼，非孤兒切字。
- **保留動態以詞定字 fallback**：使用者明確選擇「只清雜訊，留零成本相容」，請保留 `src/ezstate.cpp` 中的 `phraseSlicePrefixes` + `utf8CharAt` fallback。
- **保留極簡候選窗預設**：使用者明確選擇 `RadicalHintMode` 預設為 `Off`，且移除 `\` 單字候選旁的 `[code]` 內嵌標記。
- **保留測試 `-UNDEBUG`**：`CMakeLists.txt` 預設為 `Release` 建置，若拿掉 `-UNDEBUG` 會導致單元測試的 `assert()` 失效。
- **已知小待辦（非阻礙）**：
  - `README.md` 文字仍寫 `ez75table.so` 為 `228 KB`（最新 stripped 實測為 `232 KB`）。
  - `docs/images/settings-guide.png` 第 10 項仍為舊版勾選框（`docs/USER_GUIDE.md` 文字已更新為 `RadicalHintMode`）。
- **注意**：Linux 編譯出的 `ez75table.so`（ELF 格式）不可直接放到 macOS 使用；若在 macOS 工作，請另建 `build-macos/` 或獨立命名產物，避免覆蓋 Linux 端已提交的 `ez75table.so`。
