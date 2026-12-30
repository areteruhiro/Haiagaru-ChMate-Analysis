# Haiagaru ChMate Analysis

ChMate **0.8.10.191 dev／0.8.10.242 dev** 向けに、自作Morpheパッチの調査・改修・版間移植を行うための公開解析資料です。

Haiagaruの開発中に蓄積した調査内容、既存のフック対応表、検証結果に加え、対象APKのDEX構造を機械的に一覧化しています。シンボルの署名、継承関係、アクセスフラグ、命令数・レジスタ数、メソッド／フィールド参照の集計から、対象機能の候補を探せます。

## 対応版・収録件数

| 版 | クラス | メソッド | フィールド | 参照関係 | Haiagaruフック用クラス参照 |
|---|---:|---:|---:|---:|---:|
| 191 | 22,651 | 115,995 | 63,438 | 509,627 | 720 |
| 242 | 53,476 | 286,201 | 150,806 | 1,240,263 | 805 |

- [191版の解析資料](191/README.md)
- [242版の解析資料](242/README.md)
- [版間共通の対応表とパッチ開発手順](common/README.md)
- [過去の解析・検証資料（370ファイル）](research/README.md)
- [検証・解析ツール索引（1221ファイル）](common/verification-tools.tsv)
- [コードから抽出したシンボルの使用箇所（3798件）](common/source-symbols.tsv)

## 使い方

Python 3で圧縮されたTSVを直接調べられます。対象のバージョンと表を指定してください。

```bash
python tools/query_symbols.py 191 methods 'Lo/processAdDisplayErrorPostbackForUserError;' --column owner
python tools/query_symbols.py 242 methods 'Lo/KeJ11;' --column owner
python tools/query_symbols.py 242 references 'Lo/KeJ11;->i()[Ljava/lang/CharSequence;' --column target
```

最初に機能の対応表を参照し、版別の実在するシンボル一覧と照合してください。元APKのSHA-256は各版の `summary.json` で確認できます。元のHaiagaruのソース位置に移動して、対象メソッドの条件と検証経路を確認できます。

## 資料の基準

- Haiagaru 1.88.3時点（2026-12-30）の[開発ソース](https://github.com/areteruhiro/Haiagaru-Morphe/tree/dcf468f70c33ed7b7d88ac51cbae3ec2993a3d0c)
- 191／242のローカル検証に用いた未改変APKの構造メタデータ
- 過去の資料は調査当時の実装と検証条件を保持しています。版固有の符号化名は必ず対象APKで照合してください。
- 検証結果の集計には成功・失敗の両方が含まれます。生のログよりも各版の再現手順、検証コード、要約を参照してください。

収録形式は解析文書、構造情報、参照関係、集計値、オリジナルの補助ツールです。本資料は非公式の開発調査プロジェクトです。ChMate本体の入手は各自の利用可能な経路で行ってください。

## 関連リポジトリ

- [Haiagaru-Morphe](https://github.com/areteruhiro/Haiagaru-Morphe) — パッチの実際のソースとリリース
- [Haiagaru 1.88.3 公式リリース](https://github.com/areteruhiro/Haiagaru-Morphe/releases/tag/1.88.3)
- [Morphe](https://github.com/MorpheApp) — パッチ開発・適用環境

本リポジトリのHaiagaru由来の資料と補助コードは [GPL-3.0](LICENSE) に従います。
