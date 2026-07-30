// ============================================
// CodeSentinel - Simplified Real-Time UI
// ============================================

let currentReview = null;
let currentFilter = 'all';
let statsInterval = null;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    loadStats();
    setupFilterTabs();
    // Auto-refresh stats every 2 seconds
    statsInterval = setInterval(loadStats, 2000);
});

function setupFilterTabs() {
    document.addEventListener('click', (e) => {
        if (e.target.classList.contains('filter-tab')) {
            document.querySelectorAll('.filter-tab').forEach(t => t.classList.remove('active'));
            e.target.classList.add('active');
            currentFilter = e.target.dataset.filter;
            if (currentReview) renderFindings(currentReview.findings);
        }
    });
}

// ============================================
// STATS (Real-Time)
// ============================================
async function loadStats() {
    try {
        const response = await fetch('/api/stats');
        const stats = await response.json();
        
        updateStat('totalReviews', stats.total_reviews);
        updateStat('issuesCaught', stats.issues_caught);
        updateStat('criticalBlocked', stats.critical_blocked);
        
        const avgEl = document.getElementById('avgTime');
        if (avgEl) avgEl.textContent = stats.avg_review_time + 's';
    } catch (error) {
        console.error('Stats load failed:', error);
    }
}

function updateStat(id, value) {
    const el = document.getElementById(id);
    if (!el) return;
    const current = parseInt(el.textContent.replace(/,/g, '')) || 0;
    if (current !== value) el.textContent = value.toLocaleString();
}

// ============================================
// DEMO REVIEW
// ============================================
async function loadDemo() {
    showLoading(true);
    
    try {
        const response = await fetch('/api/review/demo', { method: 'POST' });
        const review = await response.json();
        if (review.error) throw new Error(review.error);
        
        displayReview(review);
        hideCustomForm();
        await loadStats();
        
        document.getElementById('reviewSection').scrollIntoView({ behavior: 'smooth' });
    } catch (error) {
        alert('Demo failed: ' + error.message);
    } finally {
        showLoading(false);
    }
}

// ============================================
// CUSTOM REVIEW
// ============================================
function showCustomForm() {
    document.getElementById('customFormSection').style.display = 'block';
    document.getElementById('customFormSection').scrollIntoView({ behavior: 'smooth' });
}

function hideCustomForm() {
    document.getElementById('customFormSection').style.display = 'none';
}

function loadSampleDiff() {
    document.getElementById('customTitle').value = 'Fix memory leak in parser';
    document.getElementById('customAuthor').value = 'bob.engineer';
    document.getElementById('customDiff').value = `diff --git a/parser.cpp b/parser.cpp
--- a/parser.cpp
+++ b/parser.cpp
@@ -1,5 +1,10 @@
 #include <cstdio>
+#include <cstring>
 
 void parse(char* input) {
     char buf[16];
+    strcpy(buf, input);
+    printf(input);
 }
 
 int main() {
+    char* data = (char*)malloc(100);
+    int result;
+    if (result > 0) {
+        printf("Success\\n");
+    }
+    return 0;
 }`;
}

async function submitCustomReview() {
    const diff = document.getElementById('customDiff').value.trim();
    const title = document.getElementById('customTitle').value.trim() || 'Custom Review';
    const author = document.getElementById('customAuthor').value.trim() || 'user';
    
    if (!diff) {
        alert('Please paste a diff!');
        return;
    }
    
    showLoading(true);
    
    try {
        const response = await fetch('/api/review', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ diff, title, author })
        });
        
        const review = await response.json();
        if (review.error) throw new Error(review.error);
        
        displayReview(review);
        hideCustomForm();
        await loadStats();
        
        document.getElementById('reviewSection').scrollIntoView({ behavior: 'smooth' });
    } catch (error) {
        alert('Review failed: ' + error.message);
    } finally {
        showLoading(false);
    }
}

// ============================================
// DISPLAY REVIEW
// ============================================
function displayReview(review) {
    currentReview = review;
    
    document.getElementById('emptyState').style.display = 'none';
    document.getElementById('reviewSection').style.display = 'block';
    
    // PR Header
    document.getElementById('prTitle').textContent = review.title;
    document.getElementById('prAuthor').textContent = review.author;
    document.getElementById('prBranch').textContent = review.branch;
    document.getElementById('prTime').textContent = new Date(review.timestamp).toLocaleString();
    document.getElementById('prId').textContent = review.id;
    
    // Status bar
    document.getElementById('criticalCount').textContent = review.stats.critical;
    document.getElementById('highCount').textContent = review.stats.high;
    document.getElementById('mediumCount').textContent = review.stats.medium;
    document.getElementById('lowCount').textContent = review.stats.low;
    
    // Recommendation
    const statusDot = document.getElementById('statusDot');
    const statusText = document.getElementById('statusText');
    
    if (review.recommendation === 'request_changes') {
        statusDot.className = 'status-dot status-blocked';
        statusText.textContent = 'Changes Requested - Merge Blocked';
        statusText.style.color = 'var(--critical)';
    } else if (review.recommendation === 'approve') {
        statusDot.className = 'status-dot status-approved';
        statusText.textContent = 'Approved - Ready to Merge';
        statusText.style.color = 'var(--success)';
    } else {
        statusDot.className = 'status-dot status-comment';
        statusText.textContent = 'Comments Only';
        statusText.style.color = 'var(--info)';
    }
    
    renderFindings(review.findings);
    renderSummary(review);
}

function renderFindings(findings) {
    const list = document.getElementById('findingsList');
    
    const filtered = currentFilter === 'all' 
        ? findings 
        : findings.filter(f => f.priority === currentFilter);
    
    if (filtered.length === 0) {
        list.innerHTML = `
            <div style="padding: 3rem; text-align: center; color: var(--gray-500);">
                <i class="fas fa-check-circle" style="font-size: 48px; color: var(--success); margin-bottom: 1rem;"></i>
                <h3 style="color: var(--gray-700);">No ${currentFilter} issues</h3>
                <p>Code is clean for this category!</p>
            </div>
        `;
        return;
    }
    
    list.innerHTML = filtered.map(f => `
        <div class="finding-item">
            <div class="finding-header">
                <span class="severity-badge severity-${f.priority}">${f.priority}</span>
                <span class="finding-category">${f.category}</span>
                <span class="finding-location">${f.file}:${f.line}</span>
                <span class="source-badge ${f.source === 'ai_review' ? 'source-ai' : 'source-pattern'}">
                    ${f.source === 'ai_review' ? 'AI' : 'Pattern'}
                </span>
            </div>
            <div class="finding-message">${f.message}</div>
            ${f.cwe ? `<a href="https://cwe.mitre.org/data/definitions/${f.cwe.split('-')[1]}.html" target="_blank" class="finding-cwe">${f.cwe}</a>` : ''}
            <div class="finding-suggestion">${f.suggestion}</div>
        </div>
    `).join('');
}

function renderSummary(review) {
    const content = document.getElementById('summaryContent');
    
    const recClass = review.recommendation === 'request_changes' ? 'blocked' : 'approved';
    const recIcon = review.recommendation === 'request_changes' ? 'fa-times-circle' : 'fa-check-circle';
    const recText = review.recommendation === 'request_changes' ? 'Changes Requested' : 'Approved';
    const recSubtext = review.recommendation === 'request_changes' 
        ? 'This PR cannot be merged until critical issues are fixed' 
        : 'This PR is ready to merge';
    
    content.innerHTML = `
        <div class="recommendation-box ${recClass}">
            <div class="recommendation-icon"><i class="fas ${recIcon}"></i></div>
            <div class="recommendation-text">${recText}</div>
            <div class="recommendation-subtext">${recSubtext}</div>
        </div>
        
        <div class="summary-stats">
            <div class="summary-stat">
                <div class="summary-stat-value">${review.stats.critical}</div>
                <div class="summary-stat-label">Critical</div>
            </div>
            <div class="summary-stat">
                <div class="summary-stat-value">${review.stats.high}</div>
                <div class="summary-stat-label">High</div>
            </div>
            <div class="summary-stat">
                <div class="summary-stat-value">${review.stats.medium}</div>
                <div class="summary-stat-label">Medium</div>
            </div>
            <div class="summary-stat">
                <div class="summary-stat-value">${review.stats.low}</div>
                <div class="summary-stat-label">Low</div>
            </div>
        </div>
        
        <div class="summary-meta">
            <div><span>Files changed:</span><strong>${review.files_changed}</strong></div>
            <div><span>Lines added:</span><strong>${review.lines_added}</strong></div>
            <div><span>Review time:</span><strong>${review.review_time}s</strong></div>
        </div>
        
        <div class="summary-text">
            <strong>AI Summary:</strong><br>${review.summary}
        </div>
    `;
}

// ============================================
// UTILITIES
// ============================================
function showLoading(show) {
    document.getElementById('loadingOverlay').style.display = show ? 'flex' : 'none';
}
// ============================================
// REPOSITORY SCANNING
// ============================================
function showScanForm() {
    document.getElementById('scanFormSection').style.display = 'block';
    hideCustomForm();
    document.getElementById('scanFormSection').scrollIntoView({ behavior: 'smooth' });
}

function hideScanForm() {
    document.getElementById('scanFormSection').style.display = 'none';
}

async function submitRepositoryScan() {
    const path = document.getElementById('scanPath').value.trim();
    
    if (!path) {
        alert('Please enter a path!');
        return;
    }
    
    showLoading(true);
    
    try {
        const response = await fetch('/api/scan', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ path })
        });
        
        const result = await response.json();
        if (result.error) throw new Error(result.error);
        
        if (result.files_scanned === 0) {
            alert('No C/C++ files found at that path.');
            return;
        }
        
        displayRepositoryScan(result);
        hideScanForm();
        await loadStats();
        
        document.getElementById('reviewSection').scrollIntoView({ behavior: 'smooth' });
    } catch (error) {
        alert('Scan failed: ' + error.message);
    } finally {
        showLoading(false);
    }
}

function displayRepositoryScan(result) {
    const summary = result.summary;
    const files = result.files;
    
    // Convert to review format for display
    const review = {
        id: `SCAN-${Date.now()}`,
        title: `Repository Scan: ${result.root.split(/[/\\]/).pop()}`,
        author: 'system',
        branch: 'full-scan',
        timestamp: new Date().toISOString(),
        files_changed: summary.total_files,
        lines_added: summary.total_lines,
        findings: files.flatMap(f => 
            f.findings.map(finding => ({
                ...finding,
                source: 'repository_scan',
                priority: finding.severity,
                file: f.path
            }))
        ),
        summary: result.summary ? `${result.summary.total_findings} issues found across ${result.summary.total_files} files` : '',
        recommendation: summary.critical > 0 ? 'request_changes' : 'comment',
        stats: {
            critical: summary.critical,
            high: summary.high,
            medium: summary.medium,
            low: summary.low,
            total: summary.total_findings
        },
        review_time: 0.1,
        scan_files: files  // Store for file browser
    };
    
    currentReview = review;
    displayReview(review);
    
    // Add file browser below findings
    renderFileBrowser(files);
}

function renderFileBrowser(files) {
    const browser = document.createElement('div');
    browser.className = 'file-browser';
    browser.innerHTML = `
        <div style="background: white; border: 1px solid var(--border); border-radius: 8px; margin-top: 24px; overflow: hidden;">
            <div style="padding: 16px 20px; border-bottom: 1px solid var(--border);">
                <h3 style="font-size: 14px; font-weight: 600;">
                    <i class="fas fa-folder-open"></i> Files Scanned (${files.length})
                </h3>
            </div>
            <div style="max-height: 400px; overflow-y: auto;">
                ${files.map(f => `
                    <div style="padding: 12px 20px; border-bottom: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center;">
                        <div style="flex: 1;">
                            <div style="font-family: 'JetBrains Mono', monospace; font-size: 12px; color: var(--text);">
                                ${f.path}
                            </div>
                            <div style="font-size: 11px; color: var(--text-soft); margin-top: 4px;">
                                ${f.lines || 0} lines · ${(f.size_bytes || 0 / 1024).toFixed(1)} KB
                            </div>
                        </div>
                        <div style="display: flex; gap: 8px;">
                            ${f.findings ? f.findings.filter(x => x.severity === 'critical').length : 0 > 0 ? '<span style="background: #fef2f2; color: var(--critical); padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;">' + f.findings.filter(x => x.severity === 'critical').length + ' CRIT</span>' : ''}
                            ${f.findings && f.findings.length > 0 ? `<span style="background: var(--bg-soft); color: var(--text); padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;">${f.findings.length} issues</span>` : '<span style="background: #f0fdf4; color: var(--success); padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;">✓ Clean</span>'}
                        </div>
                    </div>
                `).join('')}
            </div>
        </div>
    `;
    
    const summaryPanel = document.querySelector('.summary-panel');
    summaryPanel.parentNode.insertBefore(browser, summaryPanel.nextSibling);
}
