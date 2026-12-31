const canvas = document.getElementById("particles");
const ctx = canvas.getContext("2d");
const colors = ["#22d3ee", "#a78bfa", "#f472b6"];
const dots = [];

function resize() {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
}
resize();
window.addEventListener("resize", resize);

for (let i = 0; i < 50; i++) {
    dots.push({
        x: Math.random() * canvas.width,
        y: Math.random() * canvas.height,
        radius: Math.random() * 2 + 1,
        speedX: (Math.random() - 0.5) * 0.4,
        speedY: (Math.random() - 0.5) * 0.4,
        color: colors[i % colors.length]
    });
}

function animate() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    dots.forEach(function (dot) {
        dot.x += dot.speedX;
        dot.y += dot.speedY;

        if (dot.x < 0 || dot.x > canvas.width) { dot.speedX *= -1; }
        if (dot.y < 0 || dot.y > canvas.height) { dot.speedY *= -1; }

        ctx.beginPath();
        ctx.arc(dot.x, dot.y, dot.radius, 0, Math.PI * 2);
        ctx.fillStyle = dot.color;
        ctx.shadowBlur = 12;
        ctx.shadowColor = dot.color;
        ctx.fill();
    });

    requestAnimationFrame(animate);
}

// Phones skip the moving dots: it keeps scrolling smooth and saves battery.
if (!window.matchMedia("(prefers-reduced-motion: reduce), (max-width: 900px)").matches) {
    animate();
}