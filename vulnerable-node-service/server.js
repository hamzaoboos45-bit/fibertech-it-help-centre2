const express = require('express');
const cors = require('cors');

const app = express();

// ⚠️ هذا السطر هو ما يجعل السيرفر مصاباً (Vulnerable)
// Express يقوم تلقائياً بفك ضغط أي طلب يحمل Content-Encoding: br
app.use(express.json({ limit: '10mb' }));

app.use(cors({
    origin: 'http://localhost:3000', // الـ Frontend الخاص بك
    credentials: true
}));

// 1. مسار إحصائيات لوحة التحكم (الذي سيجلبه الـ Frontend)
app.get('/api/node-admin/stats', (req, res) => {
    res.json({
        totalTickets: 42,
        activeUsers: 15,
        criticalVulns: 1,
        systemHealth: "Vulnerable (v24.22.0)"
    });
});

// 2. مسار تسجيل الدخول (هذا المسار هو الذي سيتم ضربه بالـ Exploit)
app.post('/api/node-admin/login', (req, res) => {
    res.json({ token: "fake-admin-token-12345", message: "Login successful from Node.js" });
});

const PORT = 5001;
app.listen(PORT, () => {
    console.log(`🚨 Vulnerable Node.js API running on http://localhost:${PORT}`);
    console.log(`⚠️ WARNING: Running on Node.js v24.22.0 - CVE-2026-111497 is ACTIVE!`);
});