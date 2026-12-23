# TOOLS.md - Local Notes

The specifics of this install. The user fills these in on the workstation and changes them as needed.

## Feishu chats

- **Team group:** `oc_0467a6d5f3356469102504b423b31aa8`. Everyone who reads the research. Gets
  the reports.
- **User's channel:** `TODO`, a chat with only the user and you. Gets the operations messages. Until
  it is filled in, send them to the team group, starting with `[For the user]`.

To send to one, use the `message` tool with channel `feishu` and the chat's id as the target.

## Sources reachable without a VPN

Tested 2026-12-10 from the user's home PC with no VPN, which is on the same kind of network as this
workstation. Confirm on the workstation itself. "Opens" means the homepage answered; a page built by
JavaScript may still be empty through `web_fetch`.

* **Open:** 巨潮资讯 cninfo, 上交所, 深交所, 北交所, 证监会, 人民银行, 国家统计局, gov.cn, 中国证券报,
  上海证券报, 证券时报, 证券日报, 财新, 第一财经, 财联社, 东方财富, 新浪财经, 同花顺, 雪球, 腾讯财经,
  CNBC, the Moonshot API, the Feishu open platform, GitHub, and docs.openclaw.ai.
* **Blocked (no answer):** Reuters, Bloomberg, Financial Times.
* **Refused (HTTP 403):** Investing.com, probably as a bot check rather than a network block.
* **Tencent's price service** (`qt.gtimg.cn`, used by the market skill) works.
