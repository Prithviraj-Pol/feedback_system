(() => {
 const form=document.getElementById("feedback-form"); if(!form)return;
 const cards=[...form.querySelectorAll(".question-card")], prev=document.getElementById("previous"), next=document.getElementById("next"), submit=document.getElementById("submit-feedback"), bar=document.getElementById("progress-bar");
 let step=0;
 const show=()=>{cards.forEach((c,i)=>c.hidden=i!==step);prev.disabled=step===0;next.hidden=step===cards.length-1;submit.hidden=step!==cards.length-1;bar.style.width=((step+1)*20)+"%";bar.textContent=(step+1)+" / 5";};
 const answered=()=>{const inputs=[...cards[step].querySelectorAll('input[type="radio"]')];return inputs.some(i=>i.checked)};
 const toggleTopic=()=>{const wrap=document.getElementById("topic-wrap");if(wrap){const yes=cards[4].querySelector('input[value="Yes"]')?.checked;wrap.hidden=!yes;wrap.querySelector("textarea").required=!!yes;}};
 form.addEventListener("change",toggleTopic);
 next.addEventListener("click",()=>{if(!answered()){alert("Please select an answer before continuing.");return;}step=Math.min(step+1,4);show();toggleTopic();});
 prev.addEventListener("click",()=>{step=Math.max(step-1,0);show();toggleTopic();});
 form.addEventListener("submit",e=>{if(!answered()){e.preventDefault();alert("Please answer Question 5.");return;}toggleTopic();const t=form.querySelector('[name="training_topic"]');if(t&&t.required&&!t.value.trim()){e.preventDefault();alert("Please specify the training topic.");}});
 show();
})();
