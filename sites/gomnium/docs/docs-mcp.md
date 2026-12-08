---
source_edit: https://github.com/gomnium/docs/edit/main/sites/gomnium/docs/docs-mcp.md
---

# Documentation MCP

<!-- --8<-- [start:intro] -->

Connect your agent to the Gomnium guides and API references. Once connected, ask it to show you how to set a cache entry’s TTL in Go.

<!-- --8<-- [end:intro] -->

## Install MCP

<!-- --8<-- [start:clients] -->

=== "Codex"

    ```sh
    codex mcp add gomnium-docs --url https://mcp.gomnium.dev/mcp
    ```

=== "Gemini CLI"

    ```sh
    gemini mcp add gomnium-docs https://mcp.gomnium.dev/mcp --transport http
    ```

=== "Claude Code"

    ```sh
    claude mcp add --transport http gomnium-docs https://mcp.gomnium.dev/mcp
    ```

=== "Ollama / Open WebUI"

    In Open WebUI, open **Admin Panel → Settings → External Tools**. Add an **MCP (Streamable HTTP)** connection and enable it for a tool-capable Ollama model.

    ```text
    https://mcp.gomnium.dev/mcp
    ```

=== "ChatGPT"

    Add a custom MCP named **Gomnium Docs**. Enter the URL below and choose **Streamable HTTP** if prompted.

    ```text
    https://mcp.gomnium.dev/mcp
    ```

<!-- --8<-- [end:clients] -->
