"""
Debug panel HTML and JavaScript for Swagger/Scalar integration.

Styled similar to Django Debug Toolbar - fullscreen overlay with sidebar.
"""

DEBUG_PANEL_SCRIPT = r"""
<script>
(function() {
    // Debug Panel for django_api_kit - Django Debug Toolbar style (fullscreen)
    const DEBUG_PANEL_STYLES = `
        :root {
            --djdt-font-color: black;
            --djdt-background-color: white;
            --djdt-panel-content-background-color: #eee;
            --djdt-panel-title-background-color: #ffc;
            --djdt-table-strip-background-color: #f5f5f5;
            --djdt-table-border-color: #ccc;
        }

        #asyncApiDebug {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            z-index: 100000000;
            display: none;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            font-size: 12px;
            line-height: 1.5;
        }
        #asyncApiDebug.visible {
            display: block;
        }

        /* Sidebar */
        #asyncApiDebug .sidebar {
            position: fixed;
            top: 0;
            right: 0;
            bottom: 0;
            width: 200px;
            background: #111;
            color: #fff;
            overflow-y: auto;
            z-index: 100000001;
        }
        #asyncApiDebug .sidebar ul {
            list-style: none;
            margin: 0;
            padding: 0;
        }
        #asyncApiDebug .sidebar li {
            border-bottom: 1px solid #333;
        }
        #asyncApiDebug .sidebar li a {
            display: block;
            padding: 12px 15px;
            color: #fff;
            text-decoration: none;
            font-size: 14px;
        }
        #asyncApiDebug .sidebar li a:hover {
            background: #ffc;
            color: #111;
        }
        #asyncApiDebug .sidebar li.active {
            background: #333;
        }
        #asyncApiDebug .sidebar li.active::before {
            content: "▶";
            position: absolute;
            left: 5px;
            color: #eee;
        }
        #asyncApiDebug .sidebar li small {
            display: block;
            color: #888;
            font-size: 11px;
        }
        #asyncApiDebug .sidebar .hide-btn {
            display: block;
            padding: 12px 15px;
            color: #fff;
            text-decoration: none;
            font-size: 14px;
            border-bottom: 1px solid #333;
            cursor: pointer;
        }
        #asyncApiDebug .sidebar .hide-btn:hover {
            background: #ffc;
            color: #111;
        }

        /* Main Panel Content */
        #asyncApiDebug .panel-content {
            position: fixed;
            top: 0;
            left: 0;
            right: 200px;
            bottom: 0;
            background: var(--djdt-panel-content-background-color);
            overflow: hidden;
            display: flex;
            flex-direction: column;
        }

        /* Panel Title */
        #asyncApiDebug .panel-title {
            background: var(--djdt-panel-title-background-color);
            padding: 0 20px;
            height: 50px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-shrink: 0;
        }
        #asyncApiDebug .panel-title h3 {
            margin: 0;
            font-size: 20px;
            font-weight: normal;
            color: #333;
        }
        #asyncApiDebug .panel-title .summary {
            font-size: 13px;
            color: #666;
        }
        #asyncApiDebug .panel-title .summary .similar {
            color: #f90;
            text-decoration: underline;
            cursor: pointer;
        }
        #asyncApiDebug .panel-title .summary .duplicate {
            color: #c00;
            text-decoration: underline;
            cursor: pointer;
        }
        #asyncApiDebug .close-btn {
            width: 36px;
            height: 36px;
            border-radius: 50%;
            border: 4px solid #ddd;
            background: #fff;
            color: #999;
            font-size: 18px;
            font-weight: bold;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        #asyncApiDebug .close-btn:hover {
            background: #c0695d;
            color: #fff;
        }

        /* Scrollable Content */
        #asyncApiDebug .panel-scroll {
            flex: 1;
            overflow: auto;
            padding: 10px 20px 20px 20px;
        }

        /* Table Styles */
        #asyncApiDebug table {
            width: 100%;
            border-collapse: collapse;
            background: var(--djdt-background-color);
            border: 1px solid var(--djdt-table-border-color);
            margin-top: 10px;
        }
        #asyncApiDebug table thead th {
            background: #f5f5f5;
            padding: 8px 10px;
            text-align: left;
            font-weight: bold;
            font-size: 13px;
            border-bottom: 2px solid #ddd;
            position: sticky;
            top: 0;
        }
        #asyncApiDebug table tbody td {
            padding: 6px 10px;
            border-bottom: 1px solid #eee;
            vertical-align: top;
        }
        #asyncApiDebug table tbody tr:nth-child(odd) {
            background: var(--djdt-table-strip-background-color);
        }
        #asyncApiDebug table tbody tr:hover {
            background: #e8e8e8;
        }
        #asyncApiDebug table tbody tr.has-issue {
            background: #fff3e0;
        }
        #asyncApiDebug table tbody tr.has-issue:hover {
            background: #ffe0b2;
        }

        /* Query Cell */
        #asyncApiDebug .query-cell {
            max-width: 600px;
            font-family: ui-monospace, "SF Mono", Monaco, Consolas, monospace;
            font-size: 12px;
            position: relative;
            padding-left: 12px !important;
        }
        #asyncApiDebug .query-indicator-bar {
            position: absolute;
            left: 0;
            top: 0;
            bottom: 0;
            width: 4px;
        }
        #asyncApiDebug .toggle-btn {
            display: inline-block;
            width: 14px;
            height: 14px;
            line-height: 12px;
            text-align: center;
            background: linear-gradient(to bottom, #fff, #dcdcdc);
            border: 1px solid #999;
            cursor: pointer;
            font-size: 10px;
            margin-right: 8px;
            vertical-align: middle;
        }
        #asyncApiDebug .toggle-btn:hover {
            background: linear-gradient(to bottom, #ddd, #bbb);
        }
        #asyncApiDebug .sql-abbrev {
            color: #333;
        }
        #asyncApiDebug .sql-abbrev .kw {
            color: #008000;
            font-weight: bold;
        }
        #asyncApiDebug .sql-abbrev .tbl {
            color: #0000ff;
        }
        #asyncApiDebug .sql-full {
            display: none;
            margin: 8px 0 0 22px;
        }
        #asyncApiDebug .sql-full.visible {
            display: block;
        }
        #asyncApiDebug .sql-formatted {
            background: #f8f8f8;
            border: 1px solid #ddd;
            padding: 10px;
            white-space: pre-wrap;
            word-break: break-all;
            font-size: 11px;
            max-height: 200px;
            overflow: auto;
            line-height: 1.5;
        }
        #asyncApiDebug .sql-formatted .kw {
            color: #008000;
            font-weight: bold;
        }
        #asyncApiDebug .sql-formatted .tbl {
            color: #0000ff;
        }
        #asyncApiDebug .sql-formatted .num {
            color: #800000;
        }
        #asyncApiDebug .sql-formatted .str {
            color: #ba2121;
        }
        #asyncApiDebug .stacktrace {
            background: #fff;
            border: 1px solid #ddd;
            border-top: none;
            padding: 15px;
            font-family: ui-monospace, "SF Mono", Monaco, Consolas, monospace;
            font-size: 12px;
            max-height: 400px;
            overflow: auto;
            line-height: 1.8;
            white-space: pre-wrap;
        }
        #asyncApiDebug .stacktrace .frame {
            margin-bottom: 0;
        }
        #asyncApiDebug .stacktrace .frame-path {
            color: #666;
        }
        #asyncApiDebug .stacktrace .frame-file {
            color: #000;
            font-weight: bold;
        }
        #asyncApiDebug .stacktrace .frame-func {
            color: #000;
            font-weight: bold;
        }
        #asyncApiDebug .stacktrace .frame-lineno {
            color: #008000;
        }
        #asyncApiDebug .stacktrace .frame-code {
            color: #666;
            display: block;
            margin-left: 16px;
            font-style: italic;
            margin-bottom: 12px;
        }
        #asyncApiDebug .section-label {
            font-size: 10px;
            color: #999;
            text-transform: uppercase;
            margin-top: 8px;
            margin-bottom: 2px;
        }
        #asyncApiDebug .query-indicators {
            margin: 4px 0 0 22px;
            font-size: 11px;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        }
        #asyncApiDebug .indicator-similar {
            color: #f90;
            background: #fff8e0;
            padding: 1px 6px;
            border-radius: 2px;
            margin-right: 8px;
        }
        #asyncApiDebug .indicator-dup {
            color: #c00;
            background: #ffe0e0;
            padding: 1px 6px;
            border-radius: 2px;
        }

        /* Timeline */
        #asyncApiDebug .timeline-cell {
            width: 180px;
        }
        #asyncApiDebug .timeline-container {
            position: relative;
            height: 12px;
            background: #f0f0f0;
            border-radius: 2px;
        }
        #asyncApiDebug .timeline-bar {
            position: absolute;
            height: 100%;
            min-width: 2px;
            border-radius: 1px;
        }

        /* Time Cell */
        #asyncApiDebug .time-cell {
            width: 70px;
            text-align: right;
            font-family: ui-monospace, "SF Mono", Monaco, Consolas, monospace;
        }

        /* Action Cell */
        #asyncApiDebug .action-cell {
            width: 90px;
            white-space: nowrap;
        }
        #asyncApiDebug .action-cell button {
            background: linear-gradient(to bottom, #eee, #ccc);
            border: 1px solid #bbb;
            padding: 2px 6px;
            font-size: 11px;
            cursor: pointer;
            border-radius: 3px;
            margin-right: 3px;
        }
        #asyncApiDebug .action-cell button:hover {
            background: linear-gradient(to bottom, #ddd, #bbb);
        }
        #asyncApiDebug .action-cell button:last-child {
            margin-right: 0;
        }

        /* Floating Toggle Button (bottom right) */
        #asyncApiDebugHandle {
            position: fixed;
            bottom: 20px;
            right: 20px;
            z-index: 100000000;
            display: none;
        }
        #asyncApiDebugHandle.visible {
            display: block;
        }
        #asyncApiDebugHandle button {
            background: #111;
            color: #fff;
            border: none;
            padding: 12px 20px;
            font-size: 14px;
            font-weight: bold;
            cursor: pointer;
            display: flex;
            align-items: center;
            gap: 10px;
            border-radius: 6px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.3);
        }
        #asyncApiDebugHandle button:hover {
            background: #333;
            transform: translateY(-2px);
            box-shadow: 0 6px 16px rgba(0,0,0,0.4);
        }
        #asyncApiDebugHandle .badge {
            background: #c00;
            color: #fff;
            padding: 2px 8px;
            border-radius: 10px;
            font-size: 12px;
            min-width: 20px;
            text-align: center;
        }
        #asyncApiDebugHandle .badge.ok {
            background: #4a4;
        }

        /* No queries message */
        #asyncApiDebug .no-queries {
            text-align: center;
            padding: 40px;
            color: #666;
            font-size: 14px;
        }

        /* Modal Overlay */
        #asyncApiDebugModal {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.6);
            z-index: 100000002;
            display: none;
            align-items: center;
            justify-content: center;
        }
        #asyncApiDebugModal.visible {
            display: flex;
        }
        #asyncApiDebugModal .modal-content {
            background: #fff;
            border-radius: 8px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.3);
            max-width: 90%;
            max-height: 90%;
            overflow: hidden;
            display: flex;
            flex-direction: column;
            min-width: 600px;
        }
        #asyncApiDebugModal .modal-header {
            background: var(--djdt-panel-title-background-color);
            padding: 15px 20px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            border-bottom: 1px solid #ddd;
        }
        #asyncApiDebugModal .modal-header h4 {
            margin: 0;
            font-size: 16px;
            font-weight: 600;
            color: #333;
        }
        #asyncApiDebugModal .modal-close {
            background: none;
            border: none;
            font-size: 24px;
            cursor: pointer;
            color: #666;
            padding: 0 5px;
        }
        #asyncApiDebugModal .modal-close:hover {
            color: #c00;
        }
        #asyncApiDebugModal .modal-body {
            padding: 20px;
            overflow: auto;
            flex: 1;
            max-height: 70vh;
        }
        #asyncApiDebugModal .modal-sql {
            background: #f5f5f5;
            border: 1px solid #ddd;
            padding: 12px;
            margin-bottom: 15px;
            font-family: ui-monospace, "SF Mono", Monaco, Consolas, monospace;
            font-size: 12px;
            white-space: pre-wrap;
            word-break: break-all;
            max-height: 150px;
            overflow: auto;
        }
        #asyncApiDebugModal .result-info {
            font-size: 13px;
            color: #666;
            margin-bottom: 10px;
        }
        #asyncApiDebugModal .result-table {
            width: 100%;
            border-collapse: collapse;
            font-size: 12px;
        }
        #asyncApiDebugModal .result-table th {
            background: #f0f0f0;
            padding: 8px 10px;
            text-align: left;
            font-weight: 600;
            border: 1px solid #ddd;
            white-space: nowrap;
        }
        #asyncApiDebugModal .result-table td {
            padding: 6px 10px;
            border: 1px solid #ddd;
            vertical-align: top;
            max-width: 300px;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        #asyncApiDebugModal .result-table tr:nth-child(odd) td {
            background: #fafafa;
        }
        #asyncApiDebugModal .explain-plan {
            background: #f8f8f8;
            border: 1px solid #ddd;
            padding: 15px;
            font-family: ui-monospace, "SF Mono", Monaco, Consolas, monospace;
            font-size: 12px;
            white-space: pre-wrap;
            line-height: 1.6;
        }
        #asyncApiDebugModal .error-msg {
            color: #c00;
            background: #fee;
            padding: 15px;
            border: 1px solid #fcc;
            border-radius: 4px;
        }
        #asyncApiDebugModal .loading {
            text-align: center;
            padding: 40px;
            color: #666;
        }
    `;

    // Timeline colors
    const COLORS = [
        '#8b0000', '#006400', '#00008b', '#8b8b00', '#8b008b',
        '#008b8b', '#ff4500', '#2e8b57', '#4169e1', '#9932cc'
    ];

    // Inject styles
    const style = document.createElement('style');
    style.textContent = DEBUG_PANEL_STYLES;
    document.head.appendChild(style);

    // Create panel HTML
    const panel = document.createElement('div');
    panel.id = 'asyncApiDebug';
    panel.innerHTML = `
        <div class="panel-content">
            <div class="panel-title">
                <div>
                    <h3>SQL queries from 1 connection</h3>
                    <div class="summary" id="debugSummary"></div>
                </div>
                <button class="close-btn" onclick="window.asyncApiDebug.hide()">&times;</button>
            </div>
            <div class="panel-scroll" id="debugContent">
                <div class="no-queries">Make an API request to see SQL queries</div>
            </div>
        </div>
        <div class="sidebar">
            <a class="hide-btn" onclick="window.asyncApiDebug.hide()">Hide &raquo;</a>
            <ul>
                <li class="active">
                    <a href="#" onclick="return false;">
                        SQL
                        <small id="sidebarSqlInfo">0 queries</small>
                    </a>
                </li>
            </ul>
        </div>
    `;
    document.body.appendChild(panel);

    // Create modal for Sel/Expl results
    const modal = document.createElement('div');
    modal.id = 'asyncApiDebugModal';
    modal.innerHTML = `
        <div class="modal-content">
            <div class="modal-header">
                <h4 id="modalTitle">Query Result</h4>
                <button class="modal-close" onclick="window.asyncApiDebug.closeModal()">&times;</button>
            </div>
            <div class="modal-body" id="modalBody">
                <div class="loading">Loading...</div>
            </div>
        </div>
    `;
    document.body.appendChild(modal);

    // Close modal on background click
    modal.addEventListener('click', (e) => {
        if (e.target === modal) window.asyncApiDebug.closeModal();
    });

    // Close modal on Escape key
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            if (modal.classList.contains('visible')) {
                window.asyncApiDebug.closeModal();
            } else if (panel.classList.contains('visible')) {
                window.asyncApiDebug.hide();
            }
        }
    });

    // Create toggle button (handle)
    const handle = document.createElement('div');
    handle.id = 'asyncApiDebugHandle';
    handle.innerHTML = `
        <button onclick="window.asyncApiDebug.show()">
            SQL <span class="badge ok" id="handleBadge">0</span>
        </button>
    `;
    document.body.appendChild(handle);

    // Debug API
    window.asyncApiDebug = {
        lastDebugId: null,
        isVisible: false,
        currentData: null,

        show() {
            panel.classList.add('visible');
            handle.classList.remove('visible');
            this.isVisible = true;
        },

        hide() {
            panel.classList.remove('visible');
            handle.classList.add('visible');
            this.isVisible = false;
        },

        toggleQuery(index) {
            const fullEl = document.getElementById('sqlFull' + index);
            const toggleEl = document.getElementById('sqlToggle' + index);
            if (fullEl.classList.contains('visible')) {
                fullEl.classList.remove('visible');
                toggleEl.textContent = '+';
            } else {
                fullEl.classList.add('visible');
                toggleEl.textContent = '−';
            }
        },

        async fetchDebugData(debugId) {
            try {
                const response = await fetch(`{debug_endpoint}?id=` + debugId);
                if (response.ok) {
                    const data = await response.json();
                    this.currentData = data;
                    this.renderDebugData(data);
                }
            } catch (e) {
                console.error('Failed to fetch debug data:', e);
            }
        },

        abbreviateSql(sql) {
            let abbrev = sql
                .replace(/SELECT\\s+[\\s\\S]*?\\s+FROM/gi, 'SELECT ••• FROM')
                .replace(/INSERT INTO\\s+(\\S+)\\s*\\([^)]+\\)/gi, 'INSERT INTO $1 (•••)')
                .replace(/VALUES\\s*\\([^)]+\\)/gi, 'VALUES (•••)')
                .replace(/SET\\s+[\\s\\S]*?\\s+WHERE/gi, 'SET ••• WHERE');

            // Escape HTML entities
            abbrev = escapeHtml(abbrev);

            // Apply syntax highlighting using markers (safe strings that won't appear in SQL)
            const keywords = /\\b(SELECT|FROM|WHERE|AND|OR|ORDER BY|GROUP BY|LIMIT|INSERT INTO|UPDATE|DELETE|SET|VALUES|JOIN|LEFT JOIN|RIGHT JOIN|INNER JOIN|ASC|DESC)\\b/gi;
            abbrev = abbrev.replace(keywords, function(m) {
                return '{{KW}}' + m + '{{/KW}}';
            });

            // Highlight table names (already escaped, so &quot; instead of ")
            abbrev = abbrev.replace(/&quot;([^&]+)&quot;/g, function(m, name) {
                return '{{TBL}}"' + name + '"{{/TBL}}';
            });

            // Convert markers to HTML spans
            abbrev = abbrev
                .replace(/{{KW}}/g, '<span class="kw">')
                .replace(/{{\/KW}}/g, '</span>')
                .replace(/{{TBL}}/g, '<span class="tbl">')
                .replace(/{{\/TBL}}/g, '</span>');

            return abbrev;
        },

        formatSql(sql) {
            // Format SQL with proper indentation
            let formatted = sql;

            // Add newlines before major keywords
            formatted = formatted
                .replace(/\\s+(FROM)\\s+/gi, '\\n  $1 ')
                .replace(/\\s+(WHERE)\\s+/gi, '\\n $1 ')
                .replace(/\\s+(AND)\\s+/gi, '\\n   $1 ')
                .replace(/\\s+(OR)\\s+/gi, '\\n   $1 ')
                .replace(/\\s+(ORDER BY)\\s+/gi, '\\n $1 ')
                .replace(/\\s+(GROUP BY)\\s+/gi, '\\n $1 ')
                .replace(/\\s+(HAVING)\\s+/gi, '\\n $1 ')
                .replace(/\\s+(LIMIT)\\s+/gi, '\\n $1 ')
                .replace(/\\s+(OFFSET)\\s+/gi, '\\n $1 ')
                .replace(/\\s+(LEFT JOIN|RIGHT JOIN|INNER JOIN|JOIN)\\s+/gi, '\\n  $1 ')
                .replace(/\\s+(ON)\\s+/gi, '\\n    $1 ')
                .replace(/\\s+(SET)\\s+/gi, '\\n   $1 ')
                .replace(/\\s+(VALUES)\\s+/gi, '\\n $1 ');

            // Format SELECT columns on separate lines
            formatted = formatted.replace(/SELECT\\s+(.+?)\\s+FROM/gis, function(match, cols) {
                const columns = cols.split(',').map(function(c) { return c.trim(); });
                if (columns.length > 1) {
                    return 'SELECT ' + columns.join(',\\n       ') + '\\n  FROM';
                }
                return match;
            });

            // Escape HTML entities first
            formatted = escapeHtml(formatted);

            // Apply syntax highlighting using markers (safe strings that won't appear in SQL)
            const keywords = /\\b(SELECT|FROM|WHERE|AND|OR|ORDER BY|GROUP BY|HAVING|LIMIT|OFFSET|INSERT INTO|UPDATE|DELETE|SET|VALUES|JOIN|LEFT JOIN|RIGHT JOIN|INNER JOIN|ON|AS|DISTINCT|COUNT|SUM|AVG|MAX|MIN|IN|NOT|NULL|IS|LIKE|BETWEEN|EXISTS|UNION|ALL|ASC|DESC|CASE|WHEN|THEN|ELSE|END|CAST|COALESCE)\\b/gi;
            formatted = formatted.replace(keywords, function(m) {
                return '{{KW}}' + m + '{{/KW}}';
            });

            // Highlight table names (escaped quotes are &quot;)
            formatted = formatted.replace(/&quot;([^&]+)&quot;/g, function(m, name) {
                return '{{TBL}}"' + name + '"{{/TBL}}';
            });

            // Highlight string literals
            formatted = formatted.replace(/&#039;([^&]*)&#039;/g, function(m, str) {
                return "{{STR}}'" + str + "'{{/STR}}";
            });

            // Highlight numbers (but not inside words)
            formatted = formatted.replace(/\\b(\\d+)\\b/g, function(m, num) {
                return '{{NUM}}' + num + '{{/NUM}}';
            });

            // Convert markers to HTML spans
            formatted = formatted
                .replace(/{{KW}}/g, '<span class="kw">')
                .replace(/{{\/KW}}/g, '</span>')
                .replace(/{{TBL}}/g, '<span class="tbl">')
                .replace(/{{\/TBL}}/g, '</span>')
                .replace(/{{STR}}/g, '<span class="str">')
                .replace(/{{\/STR}}/g, '</span>')
                .replace(/{{NUM}}/g, '<span class="num">')
                .replace(/{{\/NUM}}/g, '</span>');

            return formatted;
        },

        formatStacktrace(stacktrace) {
            if (!stacktrace || !stacktrace.length) return '';

            let html = '';

            for (const frame of stacktrace) {
                // Split path into directory and filename like DDT does
                const filename = frame.filename || '';
                const lastSlash = filename.lastIndexOf('/');
                let directory = '';
                let file = filename;

                if (lastSlash >= 0) {
                    directory = filename.substring(0, lastSlash + 1);
                    file = filename.substring(lastSlash + 1);
                }

                html += '<span class="frame">';
                html += '<span class="frame-path">' + escapeHtml(directory) + '</span>';
                html += '<span class="frame-file">' + escapeHtml(file) + '</span>';
                html += ' in <span class="frame-func">' + escapeHtml(frame.function) + '</span>';
                html += '(<span class="frame-lineno">' + frame.lineno + '</span>)';
                html += '</span>';

                if (frame.code) {
                    html += '<span class="frame-code">' + escapeHtml(frame.code) + '</span>';
                }

                html += '\\n';
            }

            return html;
        },

        renderDebugData(data) {
            const summary = document.getElementById('debugSummary');
            const content = document.getElementById('debugContent');
            const sidebarInfo = document.getElementById('sidebarSqlInfo');
            const badge = document.getElementById('handleBadge');

            // Update sidebar info
            sidebarInfo.textContent = data.query_count + ' quer' + (data.query_count === 1 ? 'y' : 'ies');

            // Update handle badge
            badge.textContent = data.query_count;
            badge.className = 'badge' + (data.duplicate_count > 0 ? '' : ' ok');

            // Update summary
            let summaryHtml = '<strong>' + data.total_sql_time_ms.toFixed(2) + ' ms</strong>';
            summaryHtml += ' (' + data.query_count + ' quer' + (data.query_count === 1 ? 'y' : 'ies');
            if (data.similar_count > 0 || data.duplicate_count > 0) {
                summaryHtml += ' including';
                if (data.similar_count > 0) {
                    summaryHtml += ' <span class="similar">' + data.similar_count + ' similar</span>';
                }
                if (data.duplicate_count > 0) {
                    if (data.similar_count > 0) summaryHtml += ' and';
                    summaryHtml += ' <span class="duplicate">' + data.duplicate_count + ' duplicates</span>';
                }
            }
            summaryHtml += '.)';
            summary.innerHTML = summaryHtml;

            // Render queries
            if (data.queries.length === 0) {
                content.innerHTML = '<div class="no-queries">No SQL queries executed</div>';
                return;
            }

            // Calculate cumulative offsets for DDT-style timeline
            // Each bar's position is based on cumulative SQL time (no gaps for Python processing)
            const totalSqlTime = data.queries.reduce((sum, q) => sum + q.time_ms, 0);
            let cumulativeTime = 0;
            const queryOffsets = data.queries.map(q => {
                const offset = cumulativeTime;
                cumulativeTime += q.time_ms;
                return offset;
            });

            let html = `
                <table>
                    <thead>
                        <tr>
                            <th>Query</th>
                            <th>Timeline</th>
                            <th>Time (ms)</th>
                            <th>Action</th>
                        </tr>
                    </thead>
                    <tbody>
            `;

            data.queries.forEach((q, i) => {
                const color = q.duplicate_color || q.similar_color || COLORS[i % COLORS.length];

                // DDT-style timeline: bars are adjacent, sized by SQL time proportion
                const barLeft = totalSqlTime > 0 ? (queryOffsets[i] / totalSqlTime) * 100 : 0;
                const barWidth = totalSqlTime > 0 ? Math.max((q.time_ms / totalSqlTime) * 100, 1) : 100;
                const hasIssue = q.is_duplicate || q.is_similar;

                let indicators = '';
                if (q.is_similar) {
                    indicators += '<span class="indicator-similar">' + q.similar_count + ' similar queries.</span>';
                }
                if (q.is_duplicate) {
                    indicators += '<span class="indicator-dup">Duplicated ' + q.duplicate_count + ' times.</span>';
                }

                const hasStacktrace = q.stacktrace && Array.isArray(q.stacktrace) && q.stacktrace.length > 0;
                const indicatorColor = q.duplicate_color || q.similar_color || null;

                html += `
                    <tr class="${hasIssue ? 'has-issue' : ''}">
                        <td class="query-cell">
                            ${indicatorColor ? `<div class="query-indicator-bar" style="background: ${indicatorColor};"></div>` : ''}
                            <span class="toggle-btn" id="sqlToggle${i}" onclick="window.asyncApiDebug.toggleQuery(${i})">+</span>
                            <span class="sql-abbrev">${this.abbreviateSql(q.sql)}</span>
                            <div class="sql-full" id="sqlFull${i}">
                                <div class="sql-formatted">${this.formatSql(q.sql)}</div>
                                ${hasStacktrace ? `
                                    <div class="section-label">Stack Trace</div>
                                    <div class="stacktrace">${this.formatStacktrace(q.stacktrace)}</div>
                                ` : ''}
                            </div>
                            ${indicators ? '<div class="query-indicators">' + indicators + '</div>' : ''}
                        </td>
                        <td class="timeline-cell">
                            <div class="timeline-container">
                                <div class="timeline-bar" style="left: ${barLeft}%; width: ${barWidth}%; background: ${color};"></div>
                            </div>
                        </td>
                        <td class="time-cell">${q.time_ms.toFixed(2)}</td>
                        <td class="action-cell">
                            <button onclick="window.asyncApiDebug.executeSelect(${i})" title="Execute SELECT query">Sel</button>
                            <button onclick="window.asyncApiDebug.executeExplain(${i})" title="Show EXPLAIN plan">Expl</button>
                        </td>
                    </tr>
                `;
            });

            html += '</tbody></table>';
            content.innerHTML = html;
        },

        closeModal() {
            modal.classList.remove('visible');
        },

        showModal(title, content) {
            document.getElementById('modalTitle').textContent = title;
            document.getElementById('modalBody').innerHTML = content;
            modal.classList.add('visible');
        },

        getDebugEndpointBase() {
            // Extract base path from debug_endpoint (e.g., "./_debug/data" -> "./_debug")
            const endpoint = '{debug_endpoint}';
            return endpoint.replace('/data', '');
        },

        async executeSelect(queryIndex) {
            if (!this.currentData || !this.currentData.queries[queryIndex]) return;

            const sql = this.currentData.queries[queryIndex].sql;
            const sqlUpper = sql.trim().toUpperCase();

            // Only allow SELECT queries
            if (!sqlUpper.startsWith('SELECT')) {
                this.showModal('Error', '<div class="error-msg">Only SELECT queries can be executed.</div>');
                return;
            }

            this.showModal('Select Result', '<div class="loading">Executing query...</div>');

            try {
                const baseUrl = this.getDebugEndpointBase();
                const response = await fetch(baseUrl + '/select', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ sql: sql })
                });
                const result = await response.json();

                if (result.error) {
                    this.showModal('Error', `
                        <div class="modal-sql">${escapeHtml(sql)}</div>
                        <div class="error-msg">${escapeHtml(result.error)}</div>
                    `);
                    return;
                }

                let html = `
                    <div class="modal-sql">${escapeHtml(sql)}</div>
                    <div class="result-info">${result.row_count} row${result.row_count !== 1 ? 's' : ''} returned</div>
                `;

                if (result.columns.length > 0 && result.rows.length > 0) {
                    html += '<table class="result-table"><thead><tr>';
                    result.columns.forEach(col => {
                        html += '<th>' + escapeHtml(col) + '</th>';
                    });
                    html += '</tr></thead><tbody>';
                    result.rows.forEach(row => {
                        html += '<tr>';
                        row.forEach(cell => {
                            const cellStr = cell === null ? '<em>NULL</em>' : escapeHtml(String(cell));
                            html += '<td>' + cellStr + '</td>';
                        });
                        html += '</tr>';
                    });
                    html += '</tbody></table>';
                } else if (result.rows.length === 0) {
                    html += '<div class="result-info" style="color: #666; font-style: italic;">No rows returned</div>';
                }

                this.showModal('Select Result', html);
            } catch (e) {
                this.showModal('Error', `
                    <div class="modal-sql">${escapeHtml(sql)}</div>
                    <div class="error-msg">Failed to execute query: ${escapeHtml(e.message)}</div>
                `);
            }
        },

        async executeExplain(queryIndex) {
            if (!this.currentData || !this.currentData.queries[queryIndex]) return;

            const sql = this.currentData.queries[queryIndex].sql;
            const sqlUpper = sql.trim().toUpperCase();

            // Only allow SELECT queries
            if (!sqlUpper.startsWith('SELECT')) {
                this.showModal('Error', '<div class="error-msg">Only SELECT queries can be explained.</div>');
                return;
            }

            this.showModal('Explain Plan', '<div class="loading">Analyzing query...</div>');

            try {
                const baseUrl = this.getDebugEndpointBase();
                const response = await fetch(baseUrl + '/explain', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ sql: sql })
                });
                const result = await response.json();

                if (result.error) {
                    this.showModal('Error', `
                        <div class="modal-sql">${escapeHtml(sql)}</div>
                        <div class="error-msg">${escapeHtml(result.error)}</div>
                    `);
                    return;
                }

                const html = `
                    <div class="modal-sql">${escapeHtml(sql)}</div>
                    <div class="result-info">Query Execution Plan:</div>
                    <div class="explain-plan">${escapeHtml(result.plan)}</div>
                `;

                this.showModal('Explain Plan', html);
            } catch (e) {
                this.showModal('Error', `
                    <div class="modal-sql">${escapeHtml(sql)}</div>
                    <div class="error-msg">Failed to explain query: ${escapeHtml(e.message)}</div>
                `);
            }
        },

        interceptFetch() {
            const originalFetch = window.fetch;
            window.fetch = async (...args) => {
                const response = await originalFetch(...args);

                // Skip debug endpoints to avoid infinite loop
                const url = args[0]?.toString() || '';
                if (url.includes('/_debug/')) {
                    return response;
                }

                // Check for debug ID header
                const debugId = response.headers.get('x-debug-id');
                if (debugId && debugId !== this.lastDebugId) {
                    this.lastDebugId = debugId;
                    // Show handle
                    handle.classList.add('visible');
                    // Fetch debug data
                    this.fetchDebugData(debugId);
                }

                return response;
            };
        }
    };

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    // Start intercepting fetch requests
    window.asyncApiDebug.interceptFetch();

    // Show handle by default
    handle.classList.add('visible');
})();
</script>
"""


class DebugPanel:
    """Helper class to inject debug panel into HTML pages."""

    def __init__(self, debug_endpoint: str = "/_debug/data"):
        self.debug_endpoint = debug_endpoint

    def get_script(self) -> str:
        """Get the debug panel JavaScript with configured endpoint."""
        return DEBUG_PANEL_SCRIPT.replace("{debug_endpoint}", self.debug_endpoint)

    def inject_into_html(self, html: str) -> str:
        """Inject debug panel script into HTML before </body>."""
        script = self.get_script()
        if "</body>" in html:
            return html.replace("</body>", f"{script}</body>")
        return html + script
