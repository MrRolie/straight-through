// Same probe for the n8n containers (Node). The IP literal comes in the EGRESS_IP environment variable.
const ip = process.env.EGRESS_IP || "";
if (!/^\d+\.\d+\.\d+\.\d+$/.test(ip)) { console.log("EGRESS-PROBE error: no IP literal given"); process.exit(2); }
const s = require("net").connect({ host: ip, port: 443, timeout: 5000 });
s.on("connect", () => { console.log(`EGRESS-PROBE connected ${ip}:443`); process.exit(0); });
const blocked = (why) => { console.log(`EGRESS-PROBE blocked ${ip}:443 (${why})`); process.exit(1); };
s.on("error", (e) => blocked(e.code)); s.on("timeout", () => blocked("timeout"));
