"""手机端增强：PWA 元信息 / 横屏全周 / 底部状态条 / 滑边切周 / 分享本周图。

一次写进 tools/single_template.html 与 web/index.html，再由 build_single 产出单文件。
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CSS = """
  /* ---------- 手机端增强 ---------- */
  .nowbar{
    position:fixed;left:10px;right:10px;bottom:calc(10px + env(safe-area-inset-bottom));
    display:flex;align-items:center;gap:9px;padding:11px 14px;border-radius:14px;
    background:rgba(29,31,26,.94);backdrop-filter:blur(14px);
    border:1px solid var(--line);color:var(--fg);z-index:40;
    box-shadow:0 10px 28px rgba(0,0,0,.42);cursor:pointer;
    transition:transform .26s cubic-bezier(.22,1,.36,1),opacity .2s;
  }
  html[data-theme="light"] .nowbar{background:rgba(239,237,234,.95)}
  @media (prefers-color-scheme:light){
    html:not([data-theme="dark"]) .nowbar{background:rgba(239,237,234,.95)}
  }
  .nowbar[hidden]{display:none}
  .nowbar .k{font-size:11px;letter-spacing:.14em;color:var(--accent);flex:none}
  .nowbar .n{font-size:14px;font-weight:500;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  .nowbar .m{font-size:12px;color:var(--muted);white-space:nowrap;overflow:hidden;
    text-overflow:ellipsis;margin-left:auto;flex:none}
  @media (max-width:600px){
    body{padding-bottom:82px}
    /* 横屏：一屏七天，别再横滑 */
    .sharebtn{margin-left:6px}
  }
  @media (orientation:landscape) and (max-height:600px){
    body{padding-bottom:10px}
    .nowbar{display:none}
    .grid-frame{overflow-x:hidden !important}
    .grid{grid-template-columns:38px repeat(7,minmax(0,1fr)) !important;min-width:0 !important}
    .cell{min-height:52px !important}
    .course .n{font-size:10.5px !important}
    .course .m{font-size:9px !important}
    .gt b{font-size:9px !important}
    .gt span{font-size:8.5px !important}
    .gt em{font-size:8px !important}
    .gt i{font-size:7px !important}
  }
"""

HTML_BAR = """
<div class="nowbar" id="nowBar" hidden>
  <span class="k" id="nowKind">正在上</span>
  <span class="n" id="nowName"></span>
  <span class="m" id="nowMeta"></span>
</div>
"""

JS = """
/* ============ 手机端增强：状态条 / 滑边切周 / 分享本周图 ============ */

/* ---------- 1) 底部状态条：正在上 / 下一节 ---------- */
function minutesOf(hhmm){
  var p = (hhmm || '0:0').split(':');
  return parseInt(p[0], 10) * 60 + parseInt(p[1], 10);
}
function updateNowBar(){
  var bar = document.getElementById('nowBar');
  if (!bar) return;
  if (!matchMedia('(max-width:600px)').matches || !_days){ bar.hidden = true; return; }
  var clock = new Date();
  var nowMin = clock.getHours() * 60 + clock.getMinutes();
  var todayIso = isoOf(clock);
  var day = null;
  for (var i = 0; i < _days.length; i++){
    if (_days[i].date === todayIso) { day = _days[i]; break; }
  }
  // 今天不在本周（比如翻到别的周），就看课表里"今天"那一天
  if (!day){
    for (var j = 0; j < _days.length; j++){
      if (String(_days[j].day) === String(NOW.getDay() || 7)) { day = _days[j]; break; }
    }
  }
  if (!day || !day.courses || !day.courses.length){ bar.hidden = true; return; }

  var cs = day.courses.slice().sort(function(a, b){
    return minutesOf(a.start) - minutesOf(b.start);
  });
  var ongoing = null, next = null;
  for (var k = 0; k < cs.length; k++){
    var s = minutesOf(cs[k].start), e = minutesOf(cs[k].end);
    if (nowMin >= s && nowMin < e) { ongoing = cs[k]; break; }
    if (nowMin < s && !next) next = cs[k];
  }

  var kind = document.getElementById('nowKind');
  var name = document.getElementById('nowName');
  var meta = document.getElementById('nowMeta');
  if (ongoing){
    kind.textContent = '正在上';
    name.textContent = ongoing.name;
    meta.textContent = (ongoing.place || ongoing.location || '')
      + ' · 还剩 ' + (minutesOf(ongoing.end) - nowMin) + ' 分钟';
    bar.dataset.course = ongoing.name;
  } else if (next){
    kind.textContent = '下一节';
    name.textContent = next.name;
    meta.textContent = next.start + ' · ' + (next.place || next.location || '');
    bar.dataset.course = next.name;
  } else {
    kind.textContent = '今天';
    name.textContent = '没有课了';
    meta.textContent = '明天见';
    delete bar.dataset.course;
  }
  bar.hidden = false;
}

/* 点状态条 → 滚到那门课并闪一下 */
function initNowBar(){
  var bar = document.getElementById('nowBar');
  if (!bar) return;
  bar.addEventListener('click', function(){
    var nm = bar.dataset.course;
    if (!nm) return;
    var nodes = gridEl.querySelectorAll('.course');
    for (var i = 0; i < nodes.length; i++){
      var c = nodes[i]._c;
      if (c && c.name === nm){
        nodes[i].scrollIntoView({behavior:'smooth', block:'center', inline:'center'});
        nodes[i].classList.add('flash');
        setTimeout(function(){ nodes[i].classList.remove('flash'); }, 1200);
        return;
      }
    }
  });
  setInterval(updateNowBar, 30000);
}

/* ---------- 2) 滑到边界切周（iPhone 那种橡皮筋 + 触发震动） ---------- */
function initEdgeSwipe(){
  var frame = document.getElementById('gridFrame');
  if (!frame) return;
  var st = null;
  var THRESH = 64;

  function reset(anim){
    gridEl.style.transition = anim ? 'transform .34s cubic-bezier(.22,1,.36,1)' : 'none';
    gridEl.style.transform = '';
    gridEl.style.opacity = '';
    setTimeout(function(){ gridEl.style.transition = ''; }, anim ? 360 : 0);
  }

  frame.addEventListener('touchstart', function(e){
    if (e.touches.length !== 1) { st = null; return; }
    if (typeof drag !== 'undefined' && drag) { st = null; return; }
    st = {
      x: e.touches[0].clientX, y: e.touches[0].clientY,
      edge: null, active: false, dx: 0
    };
  }, {passive:true});

  frame.addEventListener('touchmove', function(e){
    if (!st || e.touches.length !== 1) return;
    var dx = e.touches[0].clientX - st.x;
    var dy = e.touches[0].clientY - st.y;
    if (!st.active){
      if (Math.abs(dx) < 12 || Math.abs(dx) < Math.abs(dy)) return;
      var atLeft = frame.scrollLeft <= 0;
      var atRight = frame.scrollLeft >= frame.scrollWidth - frame.clientWidth - 1;
      if (dx > 0 && atLeft) st.edge = -1;        // 拉向上一周
      else if (dx < 0 && atRight) st.edge = 1;   // 拉向下一周
      else return;
      st.active = true;
    }
    if (!st.edge) return;
    e.preventDefault();
    var pull = st.edge === -1 ? Math.min(dx, 120) : Math.max(dx, -120);
    st.dx = pull;
    var damp = pull * 0.42;                       // 橡皮筋阻尼
    gridEl.style.transition = 'none';
    gridEl.style.transform = 'translateX(' + damp + 'px)';
    gridEl.style.opacity = String(Math.max(.55, 1 - Math.abs(pull) / 260));
  }, {passive:false});

  frame.addEventListener('touchend', function(){
    if (!st || !st.active) { st = null; return; }
    var dx = st.dx, edge = st.edge;
    var st2 = st; st = null;
    reset(true);
    if (Math.abs(dx) >= THRESH){
      if (navigator.vibrate) { try { navigator.vibrate(8); } catch (err) {} }
      var target = clampWeek(curWeek + edge);
      if (target !== curWeek) showWeek(target, true);
    }
    void st2;
  });
}

/* ---------- 3) 分享本周课表为图片 ---------- */
function shareWeekImage(){
  if (!_days) return;
  var W = 1080, pad = 44, labW = 116, headH = 236, footH = 104;
  var rows = Math.max(4, Math.ceil(maxPeriodOf(_days) / 2));
  var rowH = 138;
  var colW = (W - pad * 2 - labW) / 7;
  var H = headH + 56 + rows * rowH + footH;
  var cv = document.createElement('canvas');
  cv.width = W; cv.height = H;
  var g = cv.getContext('2d');

  var dark = document.documentElement.dataset.theme === 'dark'
    || (document.documentElement.dataset.theme !== 'light'
        && matchMedia('(prefers-color-scheme:dark)').matches);
  var bg = dark ? '#151713' : '#efecea';
  var fg = dark ? '#e8e5e1' : '#151713';
  var muted = dark ? '#9a968c' : '#6f6c64';
  var line = dark ? '#3a3c34' : '#cfcabf';

  g.fillStyle = bg; g.fillRect(0, 0, W, H);
  g.textBaseline = 'top';

  // 抬头
  g.fillStyle = fg; g.font = '500 46px "Noto Sans SC",system-ui,sans-serif';
  g.fillText(DATA.meta.className || '课表', pad, 52);
  g.fillStyle = '#c09a63'; g.font = '400 26px "IBM Plex Mono",monospace';
  g.fillText('第 ' + curWeek + ' 周', pad, 116);
  var d0 = _days[0].date.slice(5).replace('-', '/');
  var d1 = _days[6].date.slice(5).replace('-', '/');
  g.fillStyle = muted;
  g.fillText(d0 + ' — ' + d1, pad + 140, 120);

  // 表头
  var top = headH;
  g.strokeStyle = line; g.lineWidth = 1;
  for (var i = 0; i < 7; i++){
    var x = pad + labW + i * colW;
    g.fillStyle = fg; g.font = '500 24px "Noto Sans SC",system-ui,sans-serif';
    g.textAlign = 'center';
    g.fillText(_days[i].weekday, x + colW / 2, top - 46);
    g.fillStyle = muted; g.font = '400 18px "IBM Plex Mono",monospace';
    g.fillText(_days[i].date.slice(5).replace('-', '/'), x + colW / 2, top - 18);
    g.textAlign = 'left';
  }

  // 网格底色
  g.fillStyle = dark ? 'rgba(255,255,255,.02)' : 'rgba(0,0,0,.02)';
  g.fillRect(pad, top, labW + colW * 7, rows * rowH);

  for (var r = 0; r < rows; r++){
    var yy = top + r * rowH;
    var sp = r * 2 + 1;
    g.fillStyle = muted; g.font = '400 17px "Noto Sans SC",system-ui,sans-serif';
    g.textAlign = 'center';
    g.fillText('第' + ['一', '二', '三', '四', '五', '六'][r] + '大节', pad + labW / 2, yy + 30);
    g.font = '400 19px "IBM Plex Mono",monospace';
    g.fillStyle = fg;
    g.fillText(DATA.periodTimes[String(sp)] || '', pad + labW / 2, yy + 58);
    g.fillStyle = muted; g.font = '400 16px "IBM Plex Mono",monospace';
    g.fillText(DATA.periodEnd[String(sp + 1)] || DATA.periodTimes[String(sp + 1)] || '',
      pad + labW / 2, yy + 84);
    g.textAlign = 'left';
    g.beginPath(); g.moveTo(pad, yy); g.lineTo(W - pad, yy); g.strokeStyle = line; g.stroke();
  }

  // 课程块
  _days.forEach(function(d, di){
    (d.courses || []).forEach(function(c){
      var r0 = Math.floor((c.startPeriod - 1) / 2);
      var r1 = Math.ceil((c.endPeriod) / 2);
      var x = pad + labW + di * colW + 4;
      var y = top + r0 * rowH + 4;
      var w = colW - 8;
      var h = Math.max(rowH * (r1 - r0) - 8, 54);
      var col = colorOf(c.name, c);
      g.fillStyle = col.bg;
      roundRect(g, x, y, w, h, 8); g.fill();
      g.fillStyle = col.border; g.fillRect(x, y, 4, h);

      g.fillStyle = fg;
      g.font = '500 21px "Noto Sans SC",system-ui,sans-serif';
      var lines = wrapText(g, c.name, w - 18);
      lines.slice(0, 3).forEach(function(t, k){
        g.fillText(t, x + 11, y + 12 + k * 27);
      });
      g.fillStyle = muted; g.font = '400 17px "Noto Sans SC",system-ui,sans-serif';
      var pl = wrapText(g, (c.place || c.location || ''), w - 18);
      var py = y + 12 + Math.min(3, lines.length) * 27 + 4;
      pl.slice(0, 2).forEach(function(t, k){
        if (py + k * 22 < y + h - 8) g.fillText(t, x + 11, py + k * 22);
      });
    });
  });

  // 页脚
  g.fillStyle = muted; g.font = '400 20px "Noto Sans SC",system-ui,sans-serif';
  g.fillText('课表说 · 离线单文件 · 共 ' + (DATA.meta.totalCourses || '') + ' 门课程',
    pad, H - footH + 26);

  cv.toBlob(function(blob){
    if (!blob) return;
    var file = new File([blob], '课表-第' + curWeek + '周.png', {type:'image/png'});
    if (navigator.canShare && navigator.canShare({files:[file]})){
      navigator.share({files:[file], title:'课表 · 第 ' + curWeek + ' 周'}).catch(function(){});
      return;
    }
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = file.name;
    a.click();
    setTimeout(function(){ URL.revokeObjectURL(a.href); }, 4000);
    if (typeof showToast === 'function') showToast('已保存本周课表图片');
  }, 'image/png');
}

function roundRect(g, x, y, w, h, r){
  g.beginPath();
  g.moveTo(x + r, y);
  g.arcTo(x + w, y, x + w, y + h, r);
  g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r);
  g.arcTo(x, y, x + w, y, r);
  g.closePath();
}
function wrapText(g, text, maxW){
  var out = [], cur = '';
  for (var i = 0; i < text.length; i++){
    var t = cur + text[i];
    if (g.measureText(t).width > maxW && cur){ out.push(cur); cur = text[i]; }
    else cur = t;
  }
  if (cur) out.push(cur);
  return out;
}
function maxPeriodOf(days){
  var m = 8;
  days.forEach(function(d){
    (d.courses || []).forEach(function(c){ if (c.endPeriod > m) m = c.endPeriod; });
  });
  return m;
}

function initMobilePlus(){
  initNowBar();
  initEdgeSwipe();
  updateNowBar();
  var btn = document.getElementById('shareWeek');
  if (btn) btn.addEventListener('click', shareWeekImage);
}
"""


def patch(path: Path) -> None:
    s = path.read_text(encoding="utf-8")
    if "initMobilePlus" in s:
        return

    # CSS：插到手机断点末尾（.sheet::after 之后）
    s = s.replace("    .sheet::after{left:12px}\n  }",
                  "    .sheet::after{left:12px}\n  }\n" + CSS, 1)

    # 分享按钮：放到「本周」旁边
    s = s.replace('<button class="ghost" id="thisWeek">本周</button>',
                  '<button class="ghost" id="thisWeek">本周</button>\n'
                  '  <button class="ghost sharebtn" id="shareWeek" title="把本周课表存成图片">分享</button>')

    # 底部状态条
    s = s.replace("<footer>", HTML_BAR + "\n<footer>", 1)

    # JS：整块插在 initPinch 之前
    s = s.replace("function initPinch(){", JS + "\nfunction initPinch(){", 1)

    # 记录当前周的天，供状态条/分享使用
    s = s.replace("function renderGrid(days){",
                  "var _days = null;\n\nfunction renderGrid(days){\n  _days = days;", 1)
    s = s.replace("  updateOvbar();\n  centerToday();", "  updateOvbar();\n  centerToday();\n  updateNowBar();", 1)

    # 启动时初始化
    s = s.replace("centerToday();\ninitPinch();", "centerToday();\ninitPinch();\ninitMobilePlus();", 1)

    # PWA 元信息
    s = s.replace('<meta name="viewport"',
                  '<meta name="theme-color" content="#151713">\n'
                  '<meta name="apple-mobile-web-app-capable" content="yes">\n'
                  '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">\n'
                  '<meta name="apple-mobile-web-app-title" content="课表说">\n'
                  '<meta name="viewport"', 1)

    path.write_text(s, encoding="utf-8")
    print(f"{path.name}: 增强功能已写入")


if __name__ == "__main__":
    for name in ("tools/single_template.html", "web/index.html"):
        f = ROOT / name
        if f.exists():
            patch(f)
