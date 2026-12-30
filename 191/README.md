# ChMate 0.8.10.191 dev 解析資料

- 元APK SHA-256 `1075cd57970099d30478badd064a8a7b64bc53e6ec8029cf5f4e7c1d27e41ec4`
- APKサイズ 25,995,319 バイト
- 22,651 クラス、115,995 メソッド、63,438 フィールド、509,627 参照関係
- Haiagaruの固定参照 34 操作／720 クラス参照

## ファイル

| 資料 | 内容 |
|---|---|
| [summary.json](summary.json) | 元APKのハッシュとDEX集計件数 |
| [class-bindings.txt](class-bindings.txt) | パッチの固定クラス集合（操作ごと） |
| [patch-bindings.tsv](patch-bindings.tsv) | 操作・対象クラス・元APKでの存在確認・元ソース位置 |
| [profile.tsv](profile.tsv) | 版固有の主要プロパティ対応表 |
| [source-symbols.tsv](source-symbols.tsv) | 開発ソースが参照する元APKシンボルと行番号 |
| [classes.tsv.gz](classes.tsv.gz) | クラス、親クラス、インターフェース、アクセスフラグ |
| [methods.tsv.gz](methods.tsv.gz) | メソッド署名・戻り値・レジスタ数・命令数・例外ブロック数 |
| [fields.tsv.gz](fields.tsv.gz) | クラス・フィールド名・型・アクセスフラグ |
| [references.tsv.gz](references.tsv.gz) | メソッドから参照されたメソッド・フィールドと参照回数 |

`patch-bindings.tsv` の `present_in_stock=false` は拡張ライブラリ導入後の対象を含みます。ローカルの素のAPKだけで一致しないクラスを探す場合は、元ソースの依存関係を確認してください。

[版間の比較・データ形式・パッチ開発手順](../common/README.md)／[過去の検証資料](../research/README.md)
