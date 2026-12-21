<div align="center">
  <img src="./assets/brand/scansci-pdf-icon.png" alt="ScanSci PDF" width="96" />
  <h1>ScanSci PDF</h1>
  <p><a href="./README.md">简体中文</a> · <strong>English</strong></p>
  <p>Find papers by title, DOI, or reading list. Download open and authorized PDFs in bulk and export citations.</p>

  <a href="https://pypi.org/project/scansci-pdf/"><img alt="PyPI" src="https://img.shields.io/pypi/v/scansci-pdf?style=flat-square" /></a>
  <a href="./LICENSE"><img alt="License" src="https://img.shields.io/badge/license-MIT-0F766E?style=flat-square" /></a>
</div>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#examples">Examples</a> ·
  <a href="#outputs">Outputs</a> ·
  <a href="#access-limits">Access limits</a> ·
  <a href="#cli-and-mcp">CLI and MCP</a> ·
  <a href="#resources">Resources</a>
</p>

**ScanSci PDF** is an agent skill, CLI, and MCP server for academic paper search and batch PDF downloads. Start with a research question, review the matches, then choose which papers to retrieve.

## Quick start

Start with an internet connection and a research topic. If your agent already has the plugin, skip to step 2.

**1. Install the plugin**

Send this request to Codex, Claude Code, Cursor, Qoder, or ZCode. In DeepSeek Harness, install `scansci-pdf` from the plugin manager.

```text
Install or update the plugin at https://github.com/Rimagination/scansci-pdf
```

**2. Find five candidate papers**

Replace the topic with your own and send the prompt to your agent.

```text
Use ScanSci PDF to find up to five papers on how green spaces cool urban heat islands.
List the title, year, and DOI or article link for each paper. Flag missing fields.
Do not download full texts yet.
```

**What to expect**

You should see a shortlist. Open a link to check whether a paper is relevant before requesting the PDF. Search requires an internet connection. Full texts require an open copy or permission to access them.

## Examples

### Get a paper and its citation from a DOI

```text
Look up DOI 10.1038/nature12373. Use only open access or my authorized institutional sources.
If the full text is available, save the PDF and export BibTeX.
Otherwise, explain why and give me the article link.
```

### Check a bibliography before downloading

Attach a CSV with a DOI column. You can also use an XLSX file, BibTeX, APA references, or plain text.

```text
Deduplicate this list by DOI and check the first five entries only.
Show the titles, open access status, and papers that require sign-in.
List uncertain cases separately. Wait for my confirmation before downloading
selected PDFs and exporting citations.
```

### Identify a paper from its Chinese title

```text
Search for the Chinese title I supplied. Give me the authors, year, journal, and source URL.
If several papers share that title, let me choose. Do not download anything yet.
```

Search can combine results from OpenAlex, Crossref, Semantic Scholar, and NCPSSD. Depending on your configuration and permissions, you can also use institutional access through WebVPN, CARSI, or EZProxy, publisher sites, and Chinese databases such as CNKI, Wanfang, and VIP.

### Check access before downloading

```text
For the selected papers, check only open copies and my authorized institutional sources.
Group the results by availability. Where access is uncertain, say so.
Show me the plan before downloading any PDF.
```

## Outputs

- **PDFs** use the `Author_Year_Title` naming pattern by default. You can also request supplementary files.
- **Citations** can be exported as BibTeX, RIS, or EndNote records, or sent to Zotero.
- **Batch reports** separate successful and failed items, with sources, diagnostics, and next steps.
- **Optional text and evidence** include Markdown from PDFs with a text layer and semantic evidence search when Sciverse is configured.

## Access limits

- Subscription content requires your own institutional credentials, network access, or other permission. A search match does not guarantee full text.
- The default configuration may include unofficial sources. Your host can restrict them. Check the active sources before downloading and request authorized sources only or set `legal_only`.
- Batch downloads require an explicit request. Review search results first. Scanned documents require a separate OCR tool.

## CLI and MCP

Use Python 3.11 or later. Install the package, check your setup, and save a search queue.

```bash
python -m pip install scansci-pdf
scansci-pdf check
scansci-pdf search "carbon cycle" --limit 5 --out q.txt
```

Look for `q.txt` in the current directory. Review the queue before deciding what to retrieve. The first command below restricts future downloads to open and authorized sources. The second tries to retrieve a single paper.

```bash
scansci-pdf config-cmd download_strategy legal_only
scansci-pdf get 10.1038/nature12373
```

For MCP, configure your client to launch `scansci-pdf run` over stdio. The [technical reference](docs/REFERENCE.md) covers client setup, optional browser dependencies, and WebVPN.

## Resources

- [Technical reference](docs/REFERENCE.md) covers clients, sources, institutional access, and troubleshooting (in Chinese).
- [Maintenance guide](docs/PLAYBOOK.md) for maintainers and advanced users (in Chinese).
- [Report an issue](https://github.com/Rimagination/scansci-pdf/issues) · [MIT license](LICENSE)

## About the author

<p align="center">
  <a href="https://raw.githubusercontent.com/Rimagination/easygee/main/assets/readme/author-card.webp"><img src="https://raw.githubusercontent.com/Rimagination/easygee/main/assets/readme/author-card.webp" width="800" alt="Contact card for 川柏同学 with GitHub handle Rimagination and a WeChat QR code. Open the full-size image."></a>
</p>

## Star History

<p align="center">
  <a href="https://www.star-history.com/?repos=Rimagination%2Fscansci-pdf&amp;type=date&amp;legend=top-left">
    <img src="./star-history.svg" width="720" alt="GitHub star history for Rimagination/scansci-pdf">
  </a>
</p>

[Open the interactive Star History chart](https://www.star-history.com/?repos=Rimagination%2Fscansci-pdf&type=date&legend=top-left)
