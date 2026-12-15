if(requireRole("client")){
 document.getElementById("welcome").textContent=`Hi, 
 ${getUser().full_name}`;
 loadClientProfile();
 loadClientProjects();
 loadFreelancers();
 document.getElementById("client-profile-form").addEventListener("submit",saveClientProfile);
 document.getElementById("project-form").addEventListener("submit",createProject);
}
async function loadClientProfile(){
    try{
        const p=await api("/clients/me/profile");
        document.getElementById("company-name").value=p?.company_name||"";
        document.getElementById("company-about").value=p?.about||""
    }
    catch(e){}}
async function saveClientProfile(e){
    e.preventDefault();
    try{
        await api("/clients/me/profile",{method:"PUT",body:JSON.stringify({company_name:document.getElementById("company-name").value,about:document.getElementById("company-about").value})});
        document.getElementById("client-profile-message").textContent="Company profile saved."
    }
    catch(e){
        document.getElementById("client-profile-message").textContent=e.message}}


async function createProject(e){
    e.preventDefault();try{await api("/projects",{
        method:"POST",body:JSON.stringify({title:document.getElementById("project-title").value,
        description:document.getElementById("project-description").value,
        category:document.getElementById("project-category").value||"General",
        required_skills:document.getElementById("project-skills").value,
        budget_min:document.getElementById("budget-min").value?Number(document.getElementById("budget-min").value):null,
        budget_max:document.getElementById("budget-max").value?Number(document.getElementById("budget-max").value):null,
        duration:document.getElementById("project-duration").value})});
        e.target.reset();
        document.getElementById("project-message").textContent="Project published.";
        loadClientProjects()}catch(err){document.getElementById("project-message").textContent=err.message}}


async function loadClientProjects(){
    try{
        const projects=await api("/clients/me/projects");
        const host=document.getElementById("client-project-list");
        host.innerHTML=projects.map(p=>`<div class="item"><h3>${esc(p.title)}
        </h3><span class="pill">${
            esc(p.status)
        }
        </span><p>${
            esc(p.description)
        }
        </p>
        <div class="item-actions"><button class="small-button" onclick="viewApplications(${p.id})">Review applications</button><button class="small-button" onclick="recommendFreelancers(${p.id})">AI recommend freelancers</button>${p.status==="open"?`<button class="small-button" onclick="closeProject(${p.id})">Close project</button>`:""}</div><div id="apps-${p.id}"></div></div>`).join("")||'<p class="empty">You have not posted any projects yet.</p>'}catch(e){document.getElementById("client-project-list").textContent=e.message}}
async function viewApplications(id){try{const apps=await api(`/projects/${id}/applications`);const host=document.getElementById(`apps-${id}`);host.innerHTML=apps.map(a=>`<div class="item"><b>${esc(a.freelancer.full_name)}</b> <span class="pill">${esc(a.status)}</span><p>${esc(a.freelancer.profile?.headline||"")}</p><small>Skills: ${esc(a.freelancer.profile?.skills||"")} · Experience: ${a.freelancer.profile?.experience_years??0} years</small><p>${esc(a.proposal)}</p><div class="item-actions"><button class="small-button" onclick="setStatus(${a.application_id},'reviewing')">Review</button><button class="small-button" onclick="setStatus(${a.application_id},'accepted')">Hire</button><button class="small-button danger" onclick="setStatus(${a.application_id},'rejected')">Reject</button></div></div>`).join("")||'<p class="empty">No applications yet.</p>'}catch(e){alert(e.message)}}
async function setStatus(id,status){if(!confirm(`Change application status to ${status}?`))return;try{await api(`/applications/${id}/status`,{method:"PATCH",body:JSON.stringify({status})});loadClientProjects()}catch(e){alert(e.message)}}
async function closeProject(id){if(!confirm("Close this project?"))return;try{await api(`/projects/${id}/close`,{method:"PATCH"});loadClientProjects()}catch(e){alert(e.message)}}
async function loadFreelancers(){try{const people=await api("/freelancers");document.getElementById("freelancer-list").innerHTML=people.map(u=>`<div class="item"><h3>${esc(u.full_name)}</h3><p>${esc(u.profile?.headline||"Freelancer profile not completed")}</p><small>Skills: ${esc(u.profile?.skills||"Not specified")} · Experience: ${u.profile?.experience_years??0} years</small></div>`).join("")||'<p class="empty">No freelancer profiles yet.</p>'}catch(e){}}
function esc(v){return String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}

async function recommendFreelancers(projectId){
    const host=document.getElementById(`apps-${projectId}`);
    host.innerHTML="<p>Agent is comparing project requirements with freelancer profiles...</p>";
    try{
        const data=await api(`/agentic/projects/${projectId}/freelancers`);
        const html=(data.recommendations||[]).map(item=>`<div class="item">
          <b>${esc(item.freelancer.full_name)}</b> <span class="pill">${item.score}% match</span>
          <p>${esc(item.freelancer.headline||"")}</p>
          <small>Skills: ${esc(item.freelancer.skills||"Not specified")} · ${item.freelancer.experience_years} years · ${esc(item.freelancer.availability||"Not specified")}</small>
          <p>${esc(item.explanation)}</p></div>`).join("")||"<p>No freelancer profiles available yet.</p>";
        host.innerHTML="<h3>AI freelancer recommendations</h3>"+html;
    }catch(e){host.textContent=e.message;}
}

async function generateProjectDescription(){
    const message=document.getElementById("client-ai-message");
    message.textContent="Preparing an editable project description...";
    try{
        const result=await api("/genai/generate",{method:"POST",body:JSON.stringify({
            kind:"project_description",
            context:{
                title:document.getElementById("project-title").value,
                description:document.getElementById("project-description").value,
                category:document.getElementById("project-category").value,
                required_skills:document.getElementById("project-skills").value,
                duration:document.getElementById("project-duration").value
            }
        })});
        document.getElementById("project-description").value=result.content;
        message.textContent=`Draft updated. Review and edit it before publishing. Source: ${result.provider}.`;
    }catch(e){message.textContent=e.message;}
}
