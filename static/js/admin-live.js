// Admin-only polling: this endpoint checks the user's admin role on every request.
const usersBody = document.getElementById("usersBody");
const analysesBody = document.getElementById("analysesBody");
function cell(value) { const td=document.createElement("td"); td.textContent=value==null||value===""?"—":String(value); return td; }
function dateText(value, length=16) { return value?String(value).slice(0,length).replace("T"," "):"—"; }
function renderUsers(users) {
 const rows=Object.values(users||{}).sort((a,b)=>(b.created_at||"").localeCompare(a.created_at||"")); usersBody.replaceChildren();
 if(!rows.length){const tr=document.createElement("tr"),td=cell("No registered users yet.");td.colSpan=5;tr.append(td);usersBody.append(tr);return;}
 rows.forEach(user=>{const tr=document.createElement("tr");tr.append(cell(user.name),cell(user.email),cell(dateText(user.created_at,10)),cell(dateText(user.last_login)),cell(user.total_analyses||0));usersBody.append(tr);});
}
function renderAnalyses(analyses) {
 const rows=Object.values(analyses||{}).sort((a,b)=>(b.created_at||"").localeCompare(a.created_at||"")).slice(0,30); analysesBody.replaceChildren();
 if(!rows.length){const tr=document.createElement("tr"),td=cell("No analyses yet.");td.colSpan=4;tr.append(td);analysesBody.append(tr);return;}
 rows.forEach(item=>{const tr=document.createElement("tr");tr.append(cell(dateText(item.created_at)),cell(item.user_email),cell(item.filename),cell(`${item.score||0}%`));analysesBody.append(tr);});
}
async function refreshAdminData(){try{const response=await fetch("/admin/data.json",{credentials:"same-origin",cache:"no-store"});if(!response.ok)return;const data=await response.json();const users=data.users||{},analyses=data.analyses||{},rows=Object.values(analyses);document.getElementById("totalUsers").textContent=Object.keys(users).length;document.getElementById("totalAnalyses").textContent=rows.length;document.getElementById("avgScore").textContent=`${rows.length?Math.round(rows.reduce((sum,row)=>sum+(Number(row.score)||0),0)/rows.length):0}%`;renderUsers(users);renderAnalyses(analyses);}catch(_){}}
if(usersBody&&analysesBody){refreshAdminData();window.setInterval(refreshAdminData,5000);}
