const API_BASE = "/api";

function getToken(){
   return localStorage.getItem("fw_token"); 
  }

function getUser(){ 
  try{
    return JSON.parse(localStorage.getItem("fw_user")||"null")
  }
  catch{
    return null
  }
  }

async function api(path, options={}){
  const headers = {
    "Content-Type":"application/json", ...(options.headers||{})
  };

  if(getToken()) headers.Authorization = `Bearer ${getToken()}`;
  const response = await fetch(`${API_BASE}${path}`, {...options, headers});

  if(response.status===204) return null;

  const data = await response.json().catch(()=>({detail:"Unexpected server response"}));

  if(!response.ok) throw new Error(data.detail || "Request failed");
  return data;
}

// to store the detailsAfter successful login
function saveSession(data){
  localStorage.setItem("fw_token",data.access_token);
  localStorage.setItem("fw_user",JSON.stringify(data.user));
}
function logout(){
  localStorage.removeItem("fw_token");
  localStorage.removeItem("fw_user");
  location.href="/"; //redirect to homepage
}

function requireRole(role){
  const u=getUser();
  if(!getToken()||!u){
    location.href="/";
    return false
  }
  if(u.role!==role){
    alert("This page is not available for your account role.");
    location.href="/";
    return false
  }
  return true
}
function money(v){
  return v===null||v===undefined?"Not specified":Number(v).toLocaleString(undefined,{maximumFractionDigits:2})
}
