document.getElementById("f").addEventListener("submit", (e) => {
  const pwd = e.target.pwd.value;
  if (!e.target.email.value.includes("@") || pwd.length < 10) {
    e.preventDefault();
    alert("Invalid input");
    e.target.reset();
  }
});
