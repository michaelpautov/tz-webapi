# PUBLUS Browser Reader WebAPI Specification

## Table of Contents

- [General Requirements](#general-requirements)
  - [Base URL](#base-url)
  - [Headers](#headers)
  - [String Processing](#string-processing)
  - [Date Format](#date-format)
  - [WebAPI Call Caching](#webapi-call-caching)
  - [HTTP Status Code Error Handling](#http-status-code-error-handling)
- [Required Functions](#required-functions)
  - [Reader Launch](#reader-launch)
  - [Content View Authorization API](#content-view-authorization-api)
  - [Content Data Retrieval](#content-data-retrieval)
- [Optional Functions](#optional-functions)
  - [End Page](#end-page)
  - [Bookmark and Reading Information Synchronization](#bookmark-and-reading-information-synchronization)
  - [Marker Synchronization](#marker-synchronization)
  - [Trial Reading Page Authorization](#trial-reading-page-authorization)
  - [CFI Functions](#cfi-functions)
  - [Content Search](#content-search)
  - [Twitter](#twitter)
  - [Facebook](#facebook)
- [Change History](#change-history)

## General Requirements

### Base URL
WebAPI is implemented on the server at the specified URL. Depending on the server policy, specify the protocol (http or https). If no protocol is specified, https is used. This must be configured in advance as a reader configuration value.

### Headers
**For cross-domain interaction** (when the domains of the reader distribution server, WebAPI server, and content distribution server differ):
- It is necessary to add the `Access-Control-Allow-Origin` header to responses from the WebAPI server and content distribution server
- Differences in subdomains or protocols (http/https) are also considered cross-domain

Example: `"Access-Control-Allow-Origin": "[reader distribution server domain]"`

**When using Cookies:**
- In cross-domain cases, cookies are not sent by the browser (IE9 limitation)
- As an alternative, set a cookie with the user identifier when launching the reader and pass it through WebAPI parameters

### String Processing
Encoding: UTF-8

### Date Format
ISO 8601 format: "2011-11-04T22:03:54+0900"

### WebAPI Call Caching
For APIs that do not require data retrieval on every call, set cache management headers (Expires, etc.) in the HTTP response. This allows the browser to return cached data for a specified period and improve performance.

### HTTP Status Code Error Handling
- HTTP Status Code errors are handled as general errors
- WebAPIs that block user operations display error messages
- WebAPIs that do not block user operations do not display errors (if display is required, notify in advance)
- Error messages are displayed only if at least 10 minutes have passed since the previous error display

## Required Functions

### Reader Launch

#### Reader Launch URL Parameters
URL must be no more than 2000 characters (IE limitation). Parameters use percent encoding.

**Format:** `[URL]/viewer.html?cid=xxx&cty=0&cti=yyy&lin=1#PAGE:10`

**Parameters:**

- **cid** - Content identifier (string)
- **cty** - Content format (number):
  - 0: EPUB (reflowable)
  - 1: EPUB Fixed Layout
  - 2: EPUB OMF (Shueisha EPUB)
- **cti** - Content title (UTF-8)
- **lin** - Trial reading mode (number):
  - 0 or missing: normal mode
  - 1: trial reading
- **sd** - Forced vertical scroll (number):
  - 0 or missing: follow content settings
  - 1: forced vertical scroll

**Page specification via hash (optional):**
- `#PAGE%3A10` - page number
- `#PAGE_LINK%3AOEBPS%2FOPS%2Fid2.xhtml` - page position (ACS)
- `#EPUBCFI%3Aepubcfi(...)` - EPUB CFI with highlighting
- `#EPUBCFI_NO_HIGHLIGHT%3Aepubcfi(...)` - EPUB CFI without highlighting

#### Cookies
Stores information for server communication (session, user identification).

- **u1** - User identifier 1
- **u2** - User identifier 2

### Content View Authorization API

**Endpoint:** `[base url]/c?cid=[content identifier]&u1=[user identifier 1]&u2=[user identifier 2]&lin=[mode]`

**Method:** GET  
**Called:** When launching the reader (blocks launch until completion)

**Parameters:**
- cid: content identifier from URL
- u1: user identifier 1 from cookie (optional)
- u2: user identifier 2 from cookie (optional)
- lin: 0 (normal) or 1 (trial reading)

**Success Response:**
```json
{
    "status": "200",
    "url": "[Content URL]",
    "cti": "[content title]",
    "lp": [last page for trial reading],
    "cty": [content format],
    "lin": [trial reading mode],
    "sd": [forced vertical scroll],
    "auth_info": {"aaa": "bbb", "ccc": "ddd"},
    "tri": "[barcode image in base64]"
}
```

**Response Fields:**
- **url** - Content URL
- **cti** - Content title (optional, if specified in URL)
- **lp** - Last page for trial reading (optional)
- **cty** - Content format (optional, if specified in URL)
- **lin** - Trial reading mode (optional, if specified in URL)
- **sd** - Forced vertical scroll (optional):
  - 0 or missing: follow content settings (if meta-information `name="scroll-direction" content="ttb"` exists)
  - 1: forced vertical scroll regardless of meta-information
- **auth_info** - Authorization information for content retrieval (optional). Converted to query string like "aaa=bbb&ccc=ddd"
- **tri** - Tracking barcode image in base64 (optional):
  - Format: BMP, 400x2 pixels, color RGB(190,190,190)
  - Displayed at the bottom of the page, barely noticeable

**Error Codes:**
- 400: parameter error
- 401: authorization required
- 403: no access rights
- 404: content not found
- 503: system unavailable

### Content Data Retrieval

#### Content Distribution Server
Must support file retrieval via HTTP GET by URL.

It is recommended to use HTTP (HTTPS is not cached by browsers, which affects speed and server load). The content is obfuscated, so HTTP is safe from a security standpoint.

## Optional Functions

### End Page

#### Enable/Disable End Page API
Parameter **lpd**:
- 1: enabled
- 0 or missing: disabled

When disabled, the normal content does not show the end page dialog. For trial reading, only a text dialog without the "Continue Reading" button is shown.

#### End Page API

**Endpoint:** `[base url]/lpi?cid=[content identifier]&u1=[user identifier 1]&u2=[user identifier 2]&lin=[mode]`

**Method:** GET  
**Called:** After reader launch, when the end page dialog is displayed

**Success Response:**
```json
{
    "status": "200",
    "url": "[purchase URL or 'invisible']",
    "tw": "[message for Twitter or 'invisible']",
    "fb": "[parameters for Facebook or 'invisible']",
    "link1": "[link URL 1 or 'invisible']",
    "link2": "[link URL 2 or 'invisible']",
    "iframe": "[iframe URL or 'invisible']"
}
```

**Response Fields:**
- **url** - For trial reading: purchase URL; for purchased: URL for next volumes
- **tw** - Message for Twitter publication
- **fb** - Parameters for Facebook (message cannot be set due to Facebook rules)
- **link1, link2** - Additional links
- **iframe** - URL for iframe embedding
- Use "invisible" to hide elements

### Bookmark and Reading Information Synchronization

#### Enable/Disable Synchronization API
Parameter **bs**:
- 1: enabled
- 0 or missing: disabled

#### Bookmark Retrieval API

**Endpoint:** `[base url]/gb?cid=[content identifier]&u1=[user identifier 1]&u2=[user identifier 2]&timestamp=[last timestamp]`

**Method:** GET  
**Called:** After reader launch, if no local updates are present, after successful call to pb

**Success Response:**
```json
{
    "status": "200",
    "timestamp": "last update time on the server",
    "date": "last viewing date",
    "position": "last position",
    "type": "content type",
    "finished": 1,
    "bookmark_suffix_max": 1,
    "bookmarks": [
        {
            "position": "bookmark position",
            "label": "page number or percentage",
            "date": "creation date",
            "name": "bookmark name (e.g., 'bookmark1')"
        }
    ]
}
```

**No Changes Response:** `{"status":"304"}`

#### Bookmark Saving API

**Endpoint:** `[base url]/pb`

**Method:** POST  
**Called:** When local changes are detected, when user changes bookmarks, periodically (every 5 seconds by default)

**Parameters:**
- **bookmark**: JSON with bookmark information (percent-encoded)
- **timestamp**: timestamp from gb (empty string for the first call)

**JSON Format for bookmark:**
```json
{
    "date": "last viewing date",
    "position": "last position",
    "pr": 36,
    "type": "content type",
    "finished": 1,
    "bookmark_suffix_max": 1,
    "bookmarks": [
        {
            "position": "bookmark position",
            "label": "page number or percentage",
            "date": "creation date",
            "name": "bookmark name"
        }
    ]
}
```

**Fields:**
- **pr** - Percentage of last reading position (0-100, integer, rounded down)

**Recommendation:** Use timestamp to detect conflicts between clients.

### Marker Synchronization

#### Enable/Disable Marker Synchronization API
Parameter **ms**:
- 1: enabled
- 0 or missing: disabled

#### Marker Retrieval API

**Endpoint:** `[base url]/gm?cid=[content identifier]&u1=[user identifier 1]&u2=[user identifier 2]&timestamp=[last timestamp]`

**Success Response:**
```json
{
    "status": "200",
    "timestamp": "last update time",
    "markers": [
        {
            "epubcfi": "marker position",
            "text": "marker text",
            "memo": "user text",
            "color": "#ffffff",
            "shape": "rect",
            "date": "creation date",
            "appendix": {
                "browser": {
                    "sidx": 0,
                    "sFile": "file",
                    "eidx": 1,
                    "eFile": "file",
                    "position": "position for different font sizes"
                }
            }
        }
    ]
}
```

**Note:** The `appendix` field may vary, it is recommended to save as text JSON.

#### Marker Saving API

**Endpoint:** `[base url]/pm`

**Method:** POST  
**Parameters:** marker (percent-encoded JSON), timestamp

### Trial Reading Page Authorization

**Endpoint:** `[base url]/lc?cid=[content identifier]&u1=[user identifier 1]&u2=[user identifier 2]&pn=[page number]`

**Method:** GET  
**Called:** When retrieving content data in trial reading mode

Used to check permission to read each page in trial reading mode.

### CFI Functions

#### Get Page by CFI

**Endpoint:** `[base url]/pfc?cid=[content identifier]&...&cfi=[CFI Range]`

**Called:** To get the page number by CFI, when displaying search results

**Parameters:**
- Standard: cid, u1, u2, lin
- For reflowable: sfs (font size), sff (font), w (width), h (height)
- cfi: CFI Range to determine text

**Response:**
```json
{
    "status": "200",
    "file": "item/xhtml/p-001.xhtml",
    "page": 0
}
```

#### Get Array Area Indices

**Endpoint:** `[base url]/ric?cid=[content identifier]&...&cfi=[CFI Range]`

**Called:** To get array area indices by CFI, when displaying markers for search results

**Response:**
```json
{
    "status": "200",
    "file": "item/xhtml/p-001.xhtml",
    "sidx": 20,
    "eidx": 100,
    "pages": [
        {
            "file": "item/xhtml/p-001.xhtml",
            "sidx": 20,
            "eidx": 100
        },
        {
            "file": "item/xhtml/p-002.xhtml",
            "sidx": 0,
            "eidx": 10
        }
    ]
}
```

**Fields:**
- **pages** - Information about areas for multiple files (optional for a single file)
- **sidx** - Starting array area index  
- **eidx** - Ending array area index

#### Get CFI

**Endpoint:** `[base url]/cri?cid=[content identifier]&...&file=[file]&sidx=[starting index]&eidx=[ending index]&efile=[ending file]`

**Called:** When retrieving a highlighted text CFI

**Response:**
```json
{
    "status": "200",
    "cfi": "epub(/6/10!/4/2/2/2/2/2[toc-001],/1:0,/1:1)",
    "text": "text area"
}
```

**Recommendation:** Set a limit on text size, as you can highlight an entire page.

### Content Search

**Endpoint:** `[base url]/s`

**Method:** POST  
**Parameters:**
- cid: content identifier
- text: text to search for
- u1, u2: user identifiers
- lin: reading mode

**Response:**
```json
{
    "status": "200",
    "hits": [
        {
            "main_text": {
                "text": "Today <em>rain</em>",
                "cfi": "/6/4!6/3/1,/1:0,/2:2"
            }
        }
    ]
}
```

**Fields:**
- **text** - Search result with context, recommended to highlight with `<em>`
- **cfi** - EPUB CFI search result

### Twitter

#### Enable/Disable Twitter
Parameter **tw**:
- 2: API and publication function enabled
- 1: only publication function
- 0 or missing: disabled

#### Get message for publication

**Endpoint:** `[base url]/tm?cid=[content identifier]&u1=[user identifier 1]&u2=[user identifier 2]&lin=[mode]`

**Method:** GET  
**Called:** After reader launch, when user clicks the icon

**Response:**
```json
{
    "status": "200",
    "msg": "[message for publication (UTF-8)]"
}
```

### Facebook

#### Enable/Disable Facebook
Parameter **fb**:
- 2: API and publication function enabled
- 1: only publication function
- 0 or missing: disabled

#### Get publication information

**Endpoint:** `[base url]/fm?cid=[content identifier]&u1=[user identifier 1]&u2=[user identifier 2]&lin=[mode]`

**Method:** GET  
**Called:** After reader launch, when user clicks the icon

**Response:**
```json
{
    "status": "200",
    "msg": "[parameters for publication]"
}
```

**Parameters for msg:**
```
?app_id=12345678&link=http://example.com&name=example
```

**Available Parameters:**
- **app_id** - Facebook application ID (required, obtained in advance)
- **link** - URL for publication
- **picture** - image for publication
- **source** - media file (priority over picture)
- **name** - link name
- **caption** - link caption
- **description** - link description

**Note:** The message for publication cannot be set due to Facebook rules.

## Change History

| Version | Date | Area of Change | Content of Change | Responsible | Approval |
|--------|------|------------------|---------------------|---------------|-------------|
| 1.0.0 | 2013/4/4 | | First version | KUBO | ASANO |
| 1.0.1 | 2013/4/8 | URL-parameters launch | Added trial reading mode specification | KUBO | ASANO |
| 1.0.2 | 2013/4/12 | Entire document | Additional descriptions and corrections | KUBO | ASANO |
| 1.0.3 | 2013/4/22 | WebAPI caching, URL-parameters, end page, all WebAPI, error handling | Additional caching, error corrections in API, API name shortening, HTTP Status handling | KUBO | ASANO |
| 1.0.4 | 2013/5/31 | Entire document | Error corrections in parameter examples, added parameters to authorization API, changed formatting, changed error display conditions, added trial reading | KUBO | ASANO |
| 1.0.5 | 2014/2/25 | End Page API, Bookmark Retrieval API, content, entire document | Added iframe parameter, added "status" field to JSON, added sub-sections to content, improved JSON readability | KUBO | IKETUI |
| 1.0.6 | 2017/5/29 | CFI Functions, URL-parameters | Added CFI functions, added page specification | SUKEI, KUBO | NAGAI |
| 1.0.7 | 2017/11/20 | Authorization API | Added auth_info parameter | KUBO | CHWE |
| 1.0.8 | 2017/11/28 | URL-parameters | Added page specification for EPUBCFI_NO_HIGHLIGHT | YAMAGUCHI | NAKAMURA |
| 1.0.9 | 2018/6/23 | CFI Retrieval, Area Index Retrieval, Marker Synchronization, Content Search | Additional CFI retrieval, added area retrieval for multiple files, added Marker Synchronization API, added Content Search API | SUKEI | NAGAI |
| 1.0.10 | 2018/3/8 | CFI Retrieval | Added text field to returned values | SUKEI | NAKAMURA |
| 1.0.11 | 2021/3/11 | Authorization API | Added tracking barcode image | SASAKI | NAKAGAWA |
| 1.0.12 | 2021/9/8 | URL-parameters, Authorization API | Added forced vertical scroll | NAKAGAWA | FUKUMOTO |
| 1.0.13 | 2021/12/2 | Forced vertical scroll | Updated forced vertical scroll usage conditions | NAKAGAWA | FUKUMOTO |
| 1.0.14 | 2023/6/6 | Bookmark Saving API | Added percentage of last reading position | NAKAGAWA | SASAKI |
