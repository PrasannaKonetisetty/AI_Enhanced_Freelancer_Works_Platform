async function generateProfileSummary(){
    const host=document.getElementById("ai-summary");
    const msg=document.getElementById("ai-message");
    msg.textContent="Generating your profile summary...";
    try{
        const result=await api("/genai/generate",{method:"POST",body:JSON.stringify({kind:"profile_summary",context:{}})});
        host.innerHTML=`<h3>Review and edit your profile summary</h3><textarea id="ai-summary-edit" rows="5" style="width:100%"></textarea><p><small>Generated using: ${esc(result.provider)}. Please verify before using.</small></p>`;
        document.getElementById("ai-summary-edit").value=result.content;
        msg.textContent="Draft ready. You can edit it before copying it to your profile.";
    }catch(e){msg.textContent=e.message;}
}
async function loadAIRecommendations(){
    const host=document.getElementById("ai-recommendations");
    document.getElementById("ai-message").textContent="Agent is retrieving your profile and open projects, then comparing skills...";
    try{
        const data=await api("/agentic/recommendations",{method:"POST",body:JSON.stringify({request:"Recommend open projects matching my saved skills, experience and availability."})});
        host.innerHTML=(data.recommendations||[]).map(item=>`<div class="item">
          <h3>${esc(item.project.title)} <span class="pill">${item.score}% match</span></h3>
          <p>${esc(item.project.description)}</p><small>${esc(item.explanation)}</small>
          <div class="item-actions"><button class="button" onclick="prepareAIProposal(${item.project.id})">Prepare proposal</button></div>
        </div>`).join("")||'<p class="empty">No open projects found. Ask a client to publish a project.</p>';
        document.getElementById("ai-message").textContent="Matching workflow completed using your database profile and open projects.";
    }catch(e){document.getElementById("ai-message").textContent=e.message;}
}
async function prepareAIProposal(projectId){
    const host=document.getElementById("ai-proposal-area");
    host.textContent="Preparing a proposal using your actual profile and this project's requirements...";
    try{
        const result=await api(`/agentic/prepare-application/${projectId}`,{method:"POST"});
        host.innerHTML=`<div class="item"><h3>Proposal for ${esc(result.project_title)}</h3><p>${esc(result.match.explanation)}</p>
          <label>Review and edit proposal<textarea id="ai-proposal-edit" rows="9" style="width:100%"></textarea></label>
          <small>Draft source: ${esc(result.generation_provider)}. Nothing is submitted automatically.</small>
          <div class="item-actions"><button class="button" onclick="submitAIApprovedApplication(${projectId})">I approve — submit application</button></div></div>`;
        document.getElementById("ai-proposal-edit").value=result.proposal;
        host.scrollIntoView({behavior:"smooth",block:"center"});
    }catch(e){host.textContent=e.message;}
}
async function submitAIApprovedApplication(projectId){
    const proposal=document.getElementById("ai-proposal-edit").value.trim();
    if(proposal.length<10){alert("Please enter a proposal of at least 10 characters.");return;}
    if(!confirm("You reviewed this proposal. Submit this application now?"))return;
    try{
        const result=await api(`/agentic/submit-application/${projectId}`,{method:"POST",body:JSON.stringify({proposal,approved:true})});
        alert(result.message);document.getElementById("ai-proposal-area").textContent="";
        loadApplications();
    }catch(e){alert(e.message);}
}
