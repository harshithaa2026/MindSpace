body {
  margin: 0;
  font-family: system-ui, sans-serif;
  background: #f5f3ff;
  color: #2d2d3a;
}
.app { max-width: 640px; margin: auto; padding: 16px; }
header { display: flex; justify-content: space-between; align-items: center; }
h1 { color: #6c5ce7; margin: 8px 0; }
.streak { background: #ffeaa7; padding: 6px 12px; border-radius: 16px; font-size: 14px; }
nav { display: flex; gap: 6px; flex-wrap: wrap; margin: 12px 0; }
nav button { background: #fff; color: #6c5ce7; border: 1px solid #6c5ce7; }
nav button.active { background: #6c5ce7; color: #fff; }
button {
  background: #6c5ce7; color: #fff; border: none; border-radius: 8px;
  padding: 8px 14px; margin: 4px 4px 4px 0; cursor: pointer; font-size: 15px;
}
button.link { background: none; color: #6c5ce7; text-decoration: underline; }
section { background: #fff; padding: 16px; border-radius: 12px; }
textarea, input, select {
  width: 100%; box-sizing: border-box; padding: 8px; margin: 4px 0;
  border: 1px solid #ccc; border-radius: 8px; font-size: 15px;
}
.question { margin-bottom: 10px; }
.result { background: #f0efff; padding: 12px; border-radius: 8px; margin-top: 12px; }
.entry { border-bottom: 1px solid #eee; padding: 8px 0; }
.crisis {
  background: #fff0f0; border: 2px solid #e17055; padding: 16px;
  border-radius: 12px; margin-bottom: 12px;
}
footer { text-align: center; font-size: 12px; color: #777; margin-top: 16px; }
.circle {
  width: 140px; height: 140px; border-radius: 50%; background: #a29bfe;
  color: #fff; display: flex; align-items: center; justify-content: center;
  margin: 16px auto; font-size: 18px; transition: transform 4s ease-in-out;
}
.circle.breathing { animation: pulse 14s infinite ease-in-out; }
@keyframes pulse {
  0% { transform: scale(0.8); }
  30% { transform: scale(1.2); }
  60% { transform: scale(1.2); }
  100% { transform: scale(0.8); }
}
.chatbox {
  max-height: 320px; overflow-y: auto; padding: 8px;
  background: #faf9ff; border-radius: 8px; margin-bottom: 8px;
}
.bubble { padding: 8px 12px; border-radius: 12px; margin: 6px 0; max-width: 85%; }
.bubble.user { background: #6c5ce7; color: #fff; margin-left: auto; }
.bubble.bot { background: #fff; border: 1px solid #ddd; }
.bubble small { display: block; margin-top: 6px; color: #777; }