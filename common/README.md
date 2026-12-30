# 191／242 共通解析とカスタムパッチ開発手順

## 版間の対応を調べる

- [主要プロパティの対応表](profile-comparison.tsv)
- [固定フック操作の比較](binding-operations.tsv)
- [開発ソース内のクラス使用箇所](source-symbols.tsv)
- [Kotlinパッチ関数一覧](patch-functions.tsv)
- [検証・解析用スクリプトのソース索引](verification-tools.tsv)
- [実機・静的検証の過去集計](local-verification-summary.tsv)

クラス名・メソッド名・フィールド名は版で変わります。両版で同じクラス名が実在していても役割が一致するとは限らないため、型・呼出し先・親クラス・該当版の検証経路を組み合わせて照合してください。

### よく利用するモデルの対応

| 用途 | 191 | 242 | 補足 |
|---|---|---|---|
| Application | `Lo/lo;` | `Ljp/syoboi/a2chMate/RoidonApp;` | アプリの初期化・復帰 |
| HOME Fragment | `Lo/r8lambdaTb_p0z6z2AqSZIga1YhmAVmiTPk;` | `Ljp/syoboi/a2chMate/ui/home/HomeFragment;` | HOMEの一覧、タブ、状態更新 |
| レスモデル | `Lo/processAdDisplayErrorPostbackForUserError;` | `Lo/KeJ11;` | 本文・表示処理・画像抽出の起点 |
| レス本文のフィールド | `c` | `h` | レスモデル上の文字列 |
| レス番号 | `o` | `o` | 版別モデルの整数フィールド |
| レス画像抽出の主な入口 | `d()[Ljava/lang/String;` | `i()[Ljava/lang/CharSequence;` | 242は画像URLから表示用配列への変換がインライン化される経路もある |
| HOME スレ行 | `Lo/onAdDisplayed$setIcon;` | `Lo/getAvailabilityStatus$r8lambdawJ5MHcSJed_CjC7r4OWD0UxyJsQ;` | 未読・履歴・スレ板順などの投影 |
| HOME スレ行の板ID／スレID | `g`／`h` | `e`／`b` | 板名やサーバー移転の別名に注意 |
| 標準設定表示 | 旧Preference系 | Composeを含む設定ホスト | 表示タイトルや行更新・再生成の扱いが異なる |

上表はHaiagaruの版別フック・ランタイム設定を起点に整理したものです。個別の操作とメソッドの完全な条件は、[元パッチソース](https://github.com/areteruhiro/Haiagaru-Morphe/tree/dcf468f70c33ed7b7d88ac51cbae3ec2993a3d0c/patches/src/main/kotlin/app/morphe/patches/chmate) と [拡張実装](https://github.com/areteruhiro/Haiagaru-Morphe/tree/dcf468f70c33ed7b7d88ac51cbae3ec2993a3d0c/extensions/chmate/src/main) で確認できます。

## 自作パッチを作るときの手順

1. `191/` または `242/` の `summary.json` に記録された元APKのSHA-256と、解析に使用するAPKを照合します。
2. 対象機能に関する過去の調査資料を読み、版別 `patch-bindings.tsv` や `source-symbols.tsv` から候補のクラスを探します。
3. `methods.tsv.gz` と `fields.tsv.gz` から署名を確認します。`references.tsv.gz` で呼出し元や、対象メソッドが触れるフィールド・別メソッドを調べます。
4. パッチの対象を版ごとに切り替えます。メソッド名に加え、引数・戻り値・実装の有無・必要な命令構造を確認します。
5. 元のメソッドから呼ばれる経路と、該当する画面を両方確認します。パッチ適用、ビルド、隔離用APKでの動作確認を行い、既存設定や履歴を含む関連機能の回帰を確認します。

### 例：レスモデルから画像の表示経路を調べる

この方法では同じ機能でも、191と242で異なる入口を選ぶことができます。

```bash
python tools/query_symbols.py 191 methods 'Lo/processAdDisplayErrorPostbackForUserError;' --column owner
python tools/query_symbols.py 242 methods 'Lo/KeJ11;' --column owner
python tools/query_symbols.py 191 references 'Lo/processAdDisplayErrorPostbackForUserError;->d()[Ljava/lang/String;' --column target
python tools/query_symbols.py 242 references 'Lo/KeJ11;->i()[Ljava/lang/CharSequence;' --column target
```

対象の `prototype` はDEX形式で、`()` の中が引数の型、末尾が戻り値の型です。`I` は `int`、`Z` は `boolean`、`V` は `void`、`L...;` は参照型、`[` は配列を表します。

`access_flags` はDEXの16進数アクセスフラグです。`code_units` は命令のコード単位数、`instructions` は命令の件数です。レジスタや命令数を版間で比べるときは、同じメソッドの役割を確認してください。

## データを再生成する

`tools/ExportDexSymbols.java` は、Morphe Desktop CLIが含むdexlib2を使ってアクセス可能なAPKから構造メタデータを取得します。Java 21を使用してください。元APKやCLIのパスは各環境で指定します。

Windows PowerShellの例です。

```powershell
javac -encoding UTF-8 -cp morphe-desktop-all.jar -d build tools/ExportDexSymbols.java
java -cp "build;morphe-desktop-all.jar" ExportDexSymbols chmate-0-8-10-191-dev.apk 191
java -cp "build;morphe-desktop-all.jar" ExportDexSymbols chmate-0-8-10-242-dev.apk 242
python tools/build_analysis_index.py ../Haiagaru-Morphe .
```

Linux/macOSではJavaのクラスパス区切りを `:` に変更します。`query_symbols.py` にはPythonの標準ライブラリのみが必要です。

## データセットの注意

- `present_in_stock` は、元APKにクラス記述子が確認できたかを示します。現行の固定参照一覧にはHaiagaru拡張・同梱ライブラリ側の対象もあり、両版とも39件は素のAPKに存在しないことを確認しました。
- `source-symbols.tsv` の `present_in_stock` はシンボルの存在する版です。特定のコード行がその版の実行経路で実際に使用されるかは、ソースの条件分岐を確認してください。
- `references.tsv.gz` は実装内のメソッド・フィールド参照の集計です。メソッドの実行回数や実行時の呼出し順を表す値ではありません。
- `local-verification-summary.tsv` は過去の構造化レポートを版別・ファイル別に集計したものです。古い失敗・途中結果も収録しているため、現行版の検証結果と区別してください。
- [過去の解析・検証資料](../research/README.md) には調査当時の226版などが記載される場合があります。現行の開発対象は191と242です。