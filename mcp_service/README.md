# Web Search MCP Server

A Model Context Protocol (MCP) server that provides web search and content extraction capabilities for AI assistants.

## Features

- **Single Page Content Extraction**: Extract clean, readable content from any web page URL
- **Browser-based Rendering**: Uses Playwright/Patchright for JavaScript-heavy sites
- **Intelligent Content Parsing**: Leverages Mozilla Readability and Cheerio for accurate extraction
- **Search Term Highlighting**: Focus extraction on relevant content using search terms

## Installation

```bash
npm install
npm run build
```

## Usage

The server provides the following MCP tool:

### `get-single-web-page-content`

Extracts content from a web page URL.

**Parameters:**
- `url` (string): The URL of the web page to extract content from
- `term` (string): A search term to highlight or focus the extraction

## Configuration

Add to your MCP configuration file (e.g., `claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "web-search": {
      "command": "node",
      "args": ["/path/to/web-search-mcp/dist/index.js"]
    }
  }
}
```

## Development

```bash
# Watch mode for development
npm run dev

# Build
npm run build

# Start server
npm start
```
