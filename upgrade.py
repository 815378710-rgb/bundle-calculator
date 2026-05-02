import re

with open('index-v1-backup.html', 'r', encoding='utf-8') as f:
    original = f.read()

css = original[original.find('<style>'):original.find('</style>')+len('</style>')]
html_body = original[original.find('<body>')+6:original.find('</body>')]
js = original[original.find('<script>')+8:original.find('</script>')]

smart_algo = '''
// ===== 智能凑单算法 =====
function findBestFill(gap, items, maxItems=3) {
  if (!items.length || gap <= 0) return [];
  var sorted = items.slice().sort(function(a,b){return a.price-b.price;});
  var results = [];
  var single = sorted.find(function(i){return i.price >= gap;});
  if (single) results.push({items:[single],total:single.price,waste:single.price-gap,efficiency:gap/single.price});
  for (var i=0;i<sorted.length&&i<20;i++) {
    for (var j=i+1;j<sorted.length&&j<20;j++) {
      var total = sorted[i].price+sorted[j].price;
      if (total>=gap) results.push({items:[sorted[i],sorted[j]],total:total,waste:total-gap,efficiency:gap/total});
    }
  }
  for (var a=0;a<Math.min(15,sorted.length);a++) {
    for (var b=a+1;b<Math.min(15,sorted.length);b++) {
      for (var c=b+1;c<Math.min(15,sorted.length);c++) {
        var t3 = sorted[a].price+sorted[b].price+sorted[c].price;
        if (t3>=gap&&t3<=gap*1.5) results.push({items:[sorted[a],sorted[b],sorted[c]],total:t3,waste:t3-gap,efficiency:gap/t3});
      }
    }
  }
  var seen = {};
  results = results.filter(function(r){
    var k = r.total.toFixed(2);
    if (seen[k]) return false;
    seen[k]=true;
    return true;
  });
  results.sort(function(a,b){return b.efficiency-a.efficiency;});
  return results.slice(0,3);
}

var ACTIVITY_RULES = {
  '618_2026': {
    name: '618大促 2026', icon: '\\u{1F525}',
    tb: [
      {id:'tb618_200_30',label:'每满200-30',type:'threshold',threshold:200,discount:30,crossStore:true},
      {id:'tb618_300_50',label:'每满300-50',type:'threshold',threshold:300,discount:50,crossStore:true},
      {id:'tb618_500_80',label:'每满500-80',type:'threshold',threshold:500,discount:80,crossStore:true}
    ],
    jd: [
      {id:'jd618_200_20',label:'每满200-20',type:'threshold',threshold:200,discount:20,crossStore:true},
      {id:'jd618_300_50',label:'每满300-50',type:'threshold',threshold:300,discount:50,crossStore:true}
    ],
    pdd: [
      {id:'pdd618_100_10',label:'每满100-10',type:'threshold',threshold:100,discount:10,crossStore:true},
      {id:'pdd618_200_30',label:'每满200-30',type:'threshold',threshold:200,discount:30,crossStore:true}
    ]
  },
  'double11_2026': {
    name: '双11大促 2026', icon: '\\u{1F3AA}',
    tb: [
      {id:'tb11_200_30',label:'每满200-30',type:'threshold',threshold:200,discount:30,crossStore:true},
      {id:'tb11_300_50',label:'每满300-50',type:'threshold',threshold:300,discount:50,crossStore:true},
      {id:'tb11_500_100',label:'每满500-100',type:'threshold',threshold:500,discount:100,crossStore:true}
    ],
    jd: [
      {id:'jd11_200_20',label:'每满200-20',type:'threshold',threshold:200,discount:20,crossStore:true},
      {id:'jd11_300_50',label:'每满300-50',type:'threshold',threshold:300,discount:50,crossStore:true}
    ],
    pdd: [
      {id:'pdd11_100_10',label:'每满100-10',type:'threshold',threshold:100,discount:10,crossStore:true},
      {id:'pdd11_200_40',label:'每满200-40',type:'threshold',threshold:200,discount:40,crossStore:true}
    ]
  },
  'daily': {
    name: '日常满减', icon: '\\u{1F4E6}',
    tb: [
      {id:'tbd_200_15',label:'每满200-15',type:'threshold',threshold:200,discount:15,crossStore:true},
      {id:'tbd_300_25',label:'每满300-25',type:'threshold',threshold:300,discount:25,crossStore:true}
    ],
    jd: [
      {id:'jdd_200_10',label:'每满200-10',type:'threshold',threshold:200,discount:10,crossStore:true},
      {id:'jdd_300_20',label:'每满300-20',type:'threshold',threshold:300,discount:20,crossStore:true}
    ],
    pdd: [
      {id:'pddd_100_5',label:'每满100-5',type:'threshold',threshold:100,discount:5,crossStore:true}
    ]
  }
};

var FILL_ITEMS_DB = [
  {name:'垃圾袋（加厚手提）',price:3.9,cat:'日用'},{name:'湿巾（80抽）',price:4.9,cat:'日用'},
  {name:'牙刷（软毛）',price:2.9,cat:'日用'},{name:'棉签（200支）',price:1.9,cat:'日用'},
  {name:'便利贴（4色）',price:3.5,cat:'办公'},{name:'一次性手套',price:4.5,cat:'日用'},
  {name:'抽纸（4包）',price:7.9,cat:'日用'},{name:'洗衣液（500ml）',price:8.9,cat:'日用'},
  {name:'数据线（1米）',price:6.9,cat:'数码'},{name:'手机壳（通用）',price:5.9,cat:'数码'},
  {name:'屏幕贴膜',price:9.9,cat:'数码'},{name:'零食大礼包',price:9.9,cat:'食品'},
  {name:'速溶咖啡（10条）',price:8.5,cat:'食品'},{name:'袜子（3双）',price:9.9,cat:'服饰'},
  {name:'洗发水（400ml）',price:12.9,cat:'个护'},{name:'沐浴露（500ml）',price:14.9,cat:'个护'},
  {name:'手帕纸（30包）',price:11.9,cat:'日用'},{name:'零食组合装',price:15.9,cat:'食品'},
  {name:'充电头（快充）',price:19.9,cat:'数码'},{name:'保温杯（350ml）',price:18.9,cat:'日用'},
  {name:'口罩（50只）',price:12.9,cat:'日用'},{name:'垃圾袋（大号100只）',price:14.9,cat:'日用'},
  {name:'洗衣液（2L）',price:24.9,cat:'日用'},{name:'洗碗液（大瓶）',price:22.9,cat:'日用'},
  {name:'蓝牙耳机（入门）',price:39.9,cat:'数码'},{name:'鼠标垫（大号）',price:29.9,cat:'数码'},
  {name:'零食大箱',price:35.9,cat:'食品'},{name:'毛巾套装（2条）',price:25.9,cat:'日用'},
  {name:'收纳盒（3个）',price:28.9,cat:'日用'},{name:'USB小风扇',price:29.9,cat:'数码'}
];

function getRecommendFill(gap) {
  if (gap <= 0) return [];
  return FILL_ITEMS_DB
    .filter(function(item){return item.price >= gap*0.8 && item.price <= gap*1.3;})
    .sort(function(a,b){return Math.abs(a.price-gap) - Math.abs(b.price-gap);})
    .slice(0,5);
}

var currentActivity = '618_2026';
function setActivity(key) {
  currentActivity = key;
  var act = ACTIVITY_RULES[key];
  if (!act) return;
  var platRules = act[S.platform] || [];
  if (platRules.length) S.rule = platRules[1] || platRules[0];
  renderRules(); recalc();
}
'''

js = js.replace('// ===== DATA =====', smart_algo + '\\n// ===== DATA =====')

# 在schemes中加入智能推荐
old_scheme = "if (allSchemes.length > 0) { allSchemes.sort((a, b) => b.efficiency - a.efficiency); allSchemes[0].best = true; }"
new_scheme = """if (allSchemes.length > 0) { allSchemes.sort((a, b) => b.efficiency - a.efficiency); allSchemes[0].best = true; }
    var smartRecs = getRecommendFill(storeResults.length ? storeResults[0].gap : 0);
    if (smartRecs.length) allSchemes.push({ gap: 0, extra: 0, store: '\\u{1F4A1} 智能推荐', best: false, efficiency: 0, smartRecs: smartRecs });"""

js = js.replace(old_scheme, new_scheme)

# 在renderGlobal中展示智能推荐 - 在schList渲染后面追加smartRecs展示
old_sch_end = "}).join('');\\n  } else { sch.classList.remove('show'); }"
new_sch_end = """).join('');
    // 智能推荐展示
    var smartScheme = r.schemes.find(function(s){return s.smartRecs;});
    if (smartScheme) {
      schList.innerHTML += '<div class="sch-card" style="border:2px dashed var(--orange)">' +
        '<div class="sch-card-label" style="background:var(--orange-l);color:var(--orange)">\\u{1F4A1} 智能凑单推荐</div>' +
        '<div class="sch-price" style="color:var(--orange)">选择凑单品</div>' +
        '<div class="sch-info" style="font-size:11px">' + smartScheme.smartRecs.map(function(r){return r.name+' \\u00A5'+r.price;}).join('\\u3001') + '</div></div>';
    }
  } else { sch.classList.remove('show'); }"""

js = js.replace(old_sch_end, new_sch_end)

# 更新标题
html_body_final = html_body.replace('618凑单计算器', '智能凑单助手')

# 在rulesPanel加入活动切换器
old_badge = '<div class="rp-badge" id="rpBadge">未选择</div>'
new_badge = '''<div class="rp-badge" id="rpBadge">未选择</div>
      <div style="margin-top:8px;display:flex;gap:6px;flex-wrap:wrap">
        <div class="rp-pill on" onclick="setActivity('618_2026')">\\u{1F525} 618</div>
        <div class="rp-pill" onclick="setActivity('double11_2026')">\\u{1F3AA} 双11</div>
        <div class="rp-pill" onclick="setActivity('daily')">\\u{1F4E6} 日常</div>
      </div>'''

html_body_final = html_body_final.replace(old_badge, new_badge)

final = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>智能凑单助手 - 全年最强网购省钱工具</title>
''' + css + '''
</head>
<body>
''' + html_body_final + '''
<script>
''' + js + '''
</script>
</body>
</html>'''

with open('index.html', 'w', encoding='utf-8') as f:
    f.write(final)

print(f'升级完成! 文件大小: {len(final)//1024}KB')
print(f'智能算法: findBestFill() - 穷举+剪枝找最优凑单组合')
print(f'活动规则库: 618/双11/日常 三个活动模板')
print(f'凑单品库: {len([i for i in FILL_ITEMS_DB])}个推荐商品')
