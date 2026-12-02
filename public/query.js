let queryState={text:'',result:null,error:'',loading:false,schema:null,connection:'Checking MySQL…'};
const examples=['Show all farmers','Show all tables','Farmers from Ludhiana','How many buyers are there?','Pending payments','Total revenue by crop','Crops where MSP is above 3000','Sales details'];
function queryPage(){
 const schema=queryState.schema;
 return heading('Database query','Enter a question in everyday language. Results are returned directly from MySQL.')+
 '<section class="query-layout"><div class="query-main"><div class="panel query-panel"><div class="query-heading"><div><h3>Enter a request</h3><p>Type a table name or describe the information you need.</p></div><span class="connection-label '+(schema?'connected':'disconnected')+'">'+esc(queryState.connection)+'</span></div>'+
 '<form id="queryForm" onsubmit="event.preventDefault();runNaturalQuery()"><label class="query-label" for="queryText">Your question</label><textarea id="queryText" maxlength="1000" rows="3" placeholder="Example: Show all farmers from Ludhiana" oninput="queryState.text=this.value">'+esc(queryState.text)+'</textarea><div class="query-actions"><span class="hint">Read-only requests. No SQL required.</span><button id="runQuery" type="submit" class="primary" '+(queryState.loading?'disabled':'')+'>'+(queryState.loading?'Running…':'Run query')+'</button></div></form>'+
 '<div class="examples-label">Example requests</div><div class="examples">'+examples.map(x=>'<button class="example" type="button" onclick="useExample(this.textContent)">'+esc(x)+'</button>').join('')+'</div></div><div id="queryResult">'+queryResult()+'</div></div>'+
 '<section class="panel schema-panel"><div class="query-heading"><div><h3>Database schema</h3><p>Available tables and views</p></div><button class="link-button" onclick="refreshQuerySchema()">Refresh</button></div><div class="schema-db"><span class="db-dot"></span>punjab_mandi</div>'+
 (schema?Object.entries(schema).map(([name,cols])=>'<details class="schema-item"><summary><span>'+esc(name)+'</span><small>'+cols.length+' columns</small></summary><div class="schema-columns">'+cols.map(c=>'<span>'+esc(c)+'</span>').join('')+'<button class="link-button" data-table="'+esc(name)+'" onclick="useExample(\'Show all \'+this.dataset.table)">Query this table</button></div></details>').join(''):'<p class="schema-help">Start the local Flask app and MySQL server to load the database schema.</p>')+
 '<div class="schema-note"><strong>Query mode</strong><p>'+ (schema&&queryState.ollama?'Local language model enabled.':'Standard English questions supported. Optional local model available for flexible wording.')+'</p></div></section></section>';
}
function queryResult(){
 if(queryState.error)return '<div class="panel query-result"><div class="query-heading"><h3>Query result</h3></div><div class="query-error" role="alert">'+esc(queryState.error)+'</div></div>';
 if(queryState.loading)return '<div class="panel query-result"><div class="query-heading"><h3>Query result</h3></div><div class="query-empty">Running your request against MySQL…</div></div>';
 const r=queryState.result;
 if(!r)return '<div class="panel query-result"><div class="query-heading"><div><h3>Query result</h3><p>MySQL result set</p></div></div><div class="query-empty"><div class="empty-table-icon">▤</div><strong>No query run yet</strong><p>Enter a request above and select Run query.</p></div></div>';
 return '<div class="panel query-result"><div class="query-heading"><div><h3>Query result</h3><p>'+r.row_count+' row'+(r.row_count===1?'':'s')+' returned · '+(r.engine==='sqlite'?'SQLite':'MySQL')+'</p></div><button class="secondary" onclick="downloadQuery()">Export CSV</button></div>'+
 '<div class="tablebox"><table class="query-table"><thead><tr><th>#</th>'+r.columns.map(c=>'<th>'+esc(c)+'</th>').join('')+'</tr></thead><tbody>'+
 (r.rows.length?r.rows.map((row,i)=>'<tr><td>'+(i+1)+'</td>'+row.map(v=>'<td>'+ (v===null?'<span class="null-value">NULL</span>':esc(v))+'</td>').join('')+'</tr>').join(''):'<tr><td colspan="'+(r.columns.length+1)+'" class="empty">No matching rows.</td></tr>')+
 '</tbody></table></div>'+(r.truncated?'<div class="table-foot">First 1,000 rows shown. Narrow your request for more specific results.</div>':'')+
 '<details class="sql-details"><summary>View executed SQL (optional)</summary><pre>'+esc(r.sql)+'</pre></details></div>';
}
function useExample(text){queryState.text=text;const el=document.querySelector('#queryText');if(el){el.value=text;el.focus()}}
async function refreshQuerySchema(){
 try{
 const response=await fetch('/api/query/schema',{cache:'no-store'}), result=await response.json();
 if(!response.ok)throw Error(result.error||'MySQL could not connect.');
 queryState.schema=result.tables;queryState.ollama=result.ollama;queryState.connection=result.engine==='sqlite'?'Live Demo (SQLite)':'Connected to MySQL';
 }catch(e){queryState.schema=null;queryState.connection='Not connected';}
 if(page==='query')render();
}
async function runNaturalQuery(){
 if(queryState.loading)return;
 queryState.text=document.querySelector('#queryText').value.trim();if(!queryState.text)return;
 queryState.loading=true;queryState.error='';queryState.result=null;render();
 try{
 const response=await fetch('/api/query',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({prompt:queryState.text})});
 if(!response.headers.get("content-type")?.includes("application/json"))throw Error("The local query API is unavailable. Start app.py in Terminal and open its local URL.");
 const result=await response.json();
 if(!response.ok)throw Error(result.error||'Query failed.');
 queryState.result=result;queryState.connection=result.engine==='sqlite'?'Live Demo (SQLite)':'Connected to MySQL';
 }catch(e){queryState.error=e.message==='Failed to fetch'?'Cannot reach the local Flask server. Open http://127.0.0.1:5000 after starting app.py.':e.message;}
 finally{queryState.loading=false;if(page==='query')render();}
}
function downloadQuery(){
 const r=queryState.result;if(!r)return;
 const cell=v=>'"'+String(v??'NULL').replace(/"/g,'""')+'"';
 const csv=[r.columns,...r.rows].map(row=>row.map(cell).join(',')).join('\r\n');
 const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
 const a=document.createElement('a');a.href=url;a.download='mysql-query-result.csv';a.click();URL.revokeObjectURL(url);
}
