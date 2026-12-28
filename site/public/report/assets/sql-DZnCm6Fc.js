import{_i as e,vi as t}from"./index-fn4zKC41.js";var n=2e3;function r(e){return e.replace(/'(?:[^']|'')*'|"(?:[^"]|"")*"|--[^\n]*|\/\*[\s\S]*?\*\//g,e=>e.startsWith(`-`)||e.startsWith(`/`)?` `:`x`)}function i(e){let t=r(e).trim().replace(/;\s*$/,``);return t.trim()?t.includes(`;`)?`several`:/^\s*\(*\s*(select|with|from|values|pivot|unpivot)\b/i.test(t)?null:`notRead`:`empty`}function a(e,t){let n=e.toLowerCase();return t.filter(e=>n.includes(e.name.toLowerCase()))}function o(t,n,r=2001){let i=t.trim().replace(/;\s*$/,``),o=a(i,n).filter(e=>e.name!==e.sqlName).map(t=>`${e(t.name)} AS (SELECT * FROM ${e(t.sqlName)})`);return`${o.length?`WITH ${o.join(`, `)} `:``}SELECT * FROM (\n${i}\n)${r===null?``:` LIMIT ${r}`}`}function s(t,n){let r=t;for(let t of[...n].sort((e,t)=>t.sqlName.length-e.sqlName.length))r=r.replaceAll(e(t.sqlName),e(t.name));return r}function c(e){let t=0,n=``,r=e.split(/('(?:[^']|'')*'|"(?:[^"]|"")*"|\(|\)|\s+)/);for(let[e,i]of r.entries()){i===`(`&&t++,i===`)`&&t--;let a=(r[e+1]??``)+(r[e+2]??``)+(r[e+3]??``);/^\s+$/.test(i)&&t<=1&&/^(select|from|where|group by|order by|having|limit|left join|join|union)\b/i.test(a.trimStart())?n+=`\n${`  `.repeat(t)}`:n+=/^\s+$/.test(i)?` `:i}return n.trim()}function l(t,n=[],r){let i=e=>n.filter(t=>t.fromTableId===e.id).length,a=t.filter(e=>e.columns.some(e=>e.dataType===`text`)&&e.columns.some(e=>e.dataType===`integer`||e.dataType===`decimal`)),o=t.find(e=>e.id===r)??a.reduce((e,t)=>e&&i(e)>=i(t)?e:t,void 0)??t[0];if(!o)return[];let s=o.columns.find(e=>e.dataType===`text`),c=o.columns.find(e=>e.dataType===`date`&&n.some(t=>t.fromTableId===o.id&&t.fromColumn===e.name)),l=c?`\nWHERE ${e(c.name)} = (SELECT MAX(${e(c.name)}) FROM ${e(o.name)})`:``,u=o.columns.find(e=>(e.dataType===`integer`||e.dataType===`decimal`)&&!(o.hiddenColumns??[]).includes(e.name)),d=[{key:`peek`,sql:`SELECT *\nFROM ${e(o.name)}\nLIMIT 100`}];return s&&u&&d.push({key:`top`,sql:`SELECT ${e(s.name)}, SUM(${e(u.name)}) AS total, COUNT(*) AS n\nFROM ${e(o.name)}${l}\nGROUP BY 1\nORDER BY total DESC`}),d.push({key:`empty`,sql:`SELECT ${o.columns.slice(0,6).map(t=>`COUNT(*) - COUNT(${e(t.name)}) AS ${e(t.name)}`).join(`,
       `)}\nFROM ${e(o.name)}`}),d}var u={TINYINT:`BIGINT`,SMALLINT:`BIGINT`,INTEGER:`BIGINT`};function d(n,r,i){let o=a(n,r),s=e=>`data/${e.sqlName.replace(/^tbl_/,``)}.csv`,c=e=>`{${e.columns.map(e=>`${t(e.name)}: ${t(u[e.sqlType]??e.sqlType)}`).join(`, `)}}`;return`"""${i.replace(/"""/g,`'''`)}

The same query on the same data as in NusaBI. The result is a pandas table.

    pip install duckdb pandas matplotlib
    python analysis.py
"""

import duckdb

con = duckdb.connect()
${o.map(t=>`con.execute("""CREATE VIEW ${e(t.name)} AS SELECT * FROM read_csv('${s(t)}', header = true, columns = ${c(t)})""")`).join(`
`)}

df = con.execute(
    """
${n.trim().replace(/;\s*$/,``)}
    """
).df()

print(df.to_string(max_rows=40))
print(len(df), "rows")

# A first picture: the first text or date column against the first number.
numbers = df.select_dtypes("number").columns
others = [c for c in df.columns if c not in numbers]
if len(numbers) and others and len(df) > 1:
    import matplotlib

    matplotlib.use("Agg")
    ax = df.head(30).plot.barh(x=others[0], y=numbers[0], legend=False, figsize=(8, 0.3 * min(len(df), 30) + 1))
    ax.invert_yaxis()
    ax.set_xlabel(numbers[0])
    ax.figure.savefig("chart.png", dpi=150, bbox_inches="tight")
    print("chart.png")
`}export{n as LAB_LIMIT,r as bareSql,i as labProblem,o as labSql,c as layoutSql,d as pythonScript,s as readableSql,l as starterSql,a as usedTables};