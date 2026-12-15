const loginForm=document.getElementById("login-form"), 
      registerForm=document.getElementById("register-form"),
      message=document.getElementById("auth-message");
      document.querySelectorAll(".tab").forEach(btn=>btn.addEventListener("click",()=>
    {
       document.querySelectorAll(".tab").forEach(x=>x.classList.remove("active"));btn.classList.add("active");
       const reg=btn.dataset.tab==="register";
       loginForm.classList.toggle("hidden",reg);
       registerForm.classList.toggle("hidden",!reg);
       message.textContent="";
}));
//Login form submit
loginForm.addEventListener("submit",async e=>{
    e.preventDefault();
    message.textContent="Signing in...";
    try{
        const d=await api("/auth/login",{
            method:"POST",body:JSON.stringify({
                email:document.getElementById("login-email").value,
                password:document.getElementById("login-password").value
            })
        });
        saveSession(d);
        goDashboard(d.user.role)
    }
    catch(err){
        message.textContent=err.message
    }
}
);

registerForm.addEventListener("submit",async e=>{
    e.preventDefault();
    message.textContent="Creating account...";
    try{
        const d=await api("/auth/register",
            {method:"POST",body:JSON.stringify({full_name:document.getElementById("reg-name").value,
                email:document.getElementById("reg-email").value,
                password:document.getElementById("reg-password").value,
                role:document.getElementById("reg-role").value})});
                saveSession(d);
                goDashboard(d.user.role)
            }
            catch(err){
                message.textContent=err.message}});

function goDashboard(role){
    location.href=role==="freelancer"?"/freelancer/dashboard.html":"/client/dashboard.html"
}

if(getToken()&&getUser())
    goDashboard(getUser().role);
