<div align="center">
  <img src="./assets/brand/scansci-pdf-icon.png" alt="ScanSci PDF" width="96" />
  <h1>ScanSci PDF</h1>
  <p><strong>简体中文</strong> · <a href="./README.en.md">English</a></p>
  <p>按 DOI、标题或文献清单查找论文，批量下载有权访问的 PDF 并导出引用。</p>

  <a href="https://pypi.org/project/scansci-pdf/"><img alt="PyPI" src="https://img.shields.io/pypi/v/scansci-pdf?style=flat-square" /></a>
  <a href="./LICENSE"><img alt="License" src="https://img.shields.io/badge/license-MIT-0F766E?style=flat-square" /></a>
</div>

<p align="center">
  <a href="#一分钟开始">一分钟开始</a> ·
  <a href="#常用案例">常用案例</a> ·
  <a href="#你会得到什么">你会得到什么</a> ·
  <a href="#使用边界">使用边界</a> ·
  <a href="#cli-与-mcp">CLI 与 MCP</a> ·
  <a href="#进阶参考">进阶参考</a>
</p>

<a id="这是什么"></a>

**ScanSci PDF** 是给 AI Agent 用的学术文献检索与下载工具，也提供 CLI 和 MCP Server。只知道研究问题也能开始。先看候选论文，再决定要下载哪些。

<a id="开始使用"></a>

## 一分钟开始

联网后只需要一个研究主题就能检索。已装好插件可直接从第 2 步开始。

**1. 安装插件**

把这句话发给 Codex、Claude Code、Cursor、Qoder 或 ZCode。DeepSeek Harness 用户可以在插件管理里安装 `scansci-pdf`。

```text
帮我安装或更新这个插件 https://github.com/Rimagination/scansci-pdf
```

**2. 找五篇候选论文**

把“城市热岛”换成你的研究主题，发给已启用插件的 Agent。

```text
用 ScanSci PDF 查找关于城市热岛与绿地降温的论文，最多列 5 篇。
每篇给出标题、年份和 DOI 或原文链接。找不到的字段标为缺失，先不要下载全文。
```

**预期结果**

你会看到一份可逐条核对的候选清单。可以点开链接确认相关性，再选一篇获取全文。检索需要联网，全文下载需要开放副本或你的访问授权。

<a id="能做什么"></a>

## 常用案例

### 有 DOI，想拿到论文和引用

```text
查找 DOI 为 10.1038/nature12373 的论文。只用开放获取或我有权限的机构来源。
如果全文可用，保存 PDF 并导出 BibTeX。否则说明原因并给出原文链接。
```

### 有一张表，想先看哪些能下载

附上带 DOI 列的 CSV。也可以提供 XLSX、BibTeX、APA 或纯文本清单。

```text
按 DOI 去重，只核对前 5 条。列出题名、开放获取状态和需要登录的条目。
暂时无法判断的单独列出。等我确认后，再下载选中的 PDF 并导出引用。
```

### 只有中文题名，想核对出处

```text
按我提供的中文题名查找论文，列出作者、年份、期刊和来源链接。
如有同名论文，列出候选让我选择。先不要下载。
```

检索可合并 OpenAlex、Crossref、Semantic Scholar 和 NCPSSD 等来源。机构与中文文献通道包括 WebVPN、CARSI、EZProxy、期刊官网、知网、万方和维普，具体取决于配置及授权。

### 确认授权后再下载

```text
对选中的论文，只查开放副本和我有权限的机构来源。按可获取、需要登录、暂时无法判断分组。
先把清单给我确认，再下载 PDF。
```

## 你会得到什么

- **PDF** 默认按“作者_年份_标题”命名，可按需获取补充材料。
- **引用** 支持 BibTeX、RIS 和 EndNote，也可推送到 Zotero。
- **批量结果** 区分成功和失败，列出来源、失败原因及后续建议。
- **可选文本与证据** 可将带文本层的 PDF 转为 Markdown。配置 Sciverse 后还可检索语义证据。

## 使用边界

- 付费全文需要你自己的机构账号、网络或其他授权。检索命中不代表可以下载。
- 默认配置可能包含灰色来源候选，实际可用来源还受宿主策略影响。下载前检查来源，按需指定“只用合法来源”或设置 `legal_only`。
- 没有明确的下载请求时，不会自动批量下载。扫描件如需 OCR，请另用识别工具。

## CLI 与 MCP

需要 Python 3.11 或更新版本。安装后检查环境，试着将检索结果保存为队列文件。

```bash
python -m pip install scansci-pdf
scansci-pdf check
scansci-pdf search "carbon cycle" --limit 5 --out q.txt
```

预期能在当前目录看到 `q.txt`。核对队列后再决定下载范围。要将后续下载限制在开放和已授权来源，可先运行下面的配置命令。第二行会尝试下载一篇论文。

```bash
scansci-pdf config-cmd download_strategy legal_only
scansci-pdf get 10.1038/nature12373
```

使用 MCP 时，将客户端的启动命令设为 `scansci-pdf run`，通过标准输入输出连接。可选浏览器依赖、WebVPN 及各客户端的配置见[完整技术参考](docs/REFERENCE.md)。

## 进阶参考

- [完整技术参考](docs/REFERENCE.md) 涵盖客户端配置、数据源、机构通道与排障。
- [维护手册](docs/PLAYBOOK.md) 供维护者与高级用户参考。
- [报告问题](https://github.com/Rimagination/scansci-pdf/issues) · [MIT 许可证](LICENSE)

<a id="english"></a>

[Read in English →](./README.en.md)

## 作者名片

<p align="center">
  <a href="https://raw.githubusercontent.com/Rimagination/easygee/main/assets/readme/author-card.webp"><img src="https://raw.githubusercontent.com/Rimagination/easygee/main/assets/readme/author-card.webp" width="800" alt="川柏同学的名片，含 GitHub 账号 Rimagination 和微信二维码。点击查看原图。"></a>
</p>

## Star History

<p align="center">
  <a href="https://www.star-history.com/?repos=Rimagination%2Fscansci-pdf&amp;type=date&amp;legend=top-left">
    <img src="./star-history.svg" width="720" alt="GitHub Star 变化曲线 · Rimagination/scansci-pdf">
  </a>
</p>

[查看交互版 Star History](https://www.star-history.com/?repos=Rimagination%2Fscansci-pdf&type=date&legend=top-left)
