
const searchBox = document.getElementById("searchBox");
const idSelect = document.getElementById("idSelect");

searchBox.addEventListener("input", function() {
    
    const text = searchBox.value.toLowerCase();
    
    for (let option of idSelect.options) {
        const optionText = option.text.toLowerCase();
        
        if (optionText.includes(text)) {
            option.style.display = "";       
        } else {
            option.style.display = "none";   
        }
    }
});
