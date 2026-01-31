# AI KEY - Browser Extension

**Real-time AI writing assistance for Chrome/Edge**

## 🎯 Features

### **Dual Suggestion System**

- **Section 1: N-gram Words** - 3 instant word completions (<10ms)
- **Section 2: LLM Sentence** - Context-aware sentence completion (~300ms)

### **Keyboard Shortcuts**

| Shortcut           | Action                |
| ------------------ | --------------------- |
| `Tab`              | Accept suggestion     |
| `Esc`              | Dismiss suggestion    |
| `Ctrl + →`         | Accept word forward   |
| `Ctrl + ←`         | Accept word backward  |
| `Ctrl + Shift + V` | Voice input           |
| `Ctrl + Shift + R` | Rewrite selected text |
| `Ctrl + Shift + P` | Pause/Resume AI       |

### **Smart Context Detection**

- Gmail: Extracts recipient, subject
- LinkedIn: Detects post type
- Slack: Identifies channel
- Google Docs: Reads document title
- GitHub: Parses repo, issue number

---

## 📦 Installation

### **Development Mode**

1. **Start Backend**

   ```bash
   cd backend
   uv run uvicorn main:app --reload
   ```

2. **Load Extension**
   - Open Chrome/Edge
   - Navigate to `chrome://extensions/`
   - Enable "Developer mode"
   - Click "Load unpacked"
   - Select `backend/extension/` folder

3. **Configure**
   - Click extension icon
   - Set backend URL: `http://localhost:8000`
   - Login with your credentials

---

## 🚀 Usage

1. **Focus any text field** (input, textarea, contentEditable)
2. **Start typing** - N-gram suggestions appear instantly
3. **Pause typing** - LLM sentence appears after 500ms
4. **Press Tab** - Accept suggestion
5. **Press Esc** - Dismiss

### **Floating Icon**

- Appears at bottom-right of text fields
- Click to enter custom AI prompt

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────┐
│              BROWSER EXTENSION                  │
├─────────────────────────────────────────────────┤
│                                                 │
│  Content Scripts:                               │
│  • dom-monitor.js - Text field detection       │
│  • suggestion-overlay.js - Two-section UI       │
│  • keyboard-handler.js - Shortcuts             │
│  • context-extractor.js - App-specific logic   │
│  • icon-manager.js - Floating icon             │
│                                                 │
│  Background:                                    │
│  • service-worker.js - API communication        │
│                                                 │
│  Popup:                                         │
│  • Settings, shortcuts, privacy controls        │
│                                                 │
└─────────────────────────────────────────────────┘
                    ↓
          FastAPI Backend (localhost:8000)
```

---

## 📁 File Structure

```
extension/
├── manifest.json              # Extension config (V3)
├── background/
│   └── service-worker.js      # Background tasks
├── content/
│   ├── content.js             # Main orchestrator
│   ├── dom-monitor.js         # Text field detection
│   ├── suggestion-overlay.js  # Dual suggestion UI
│   ├── keyboard-handler.js    # Shortcuts
│   ├── context-extractor.js   # Rich context
│   ├── icon-manager.js        # Floating icon
│   └── styles.css             # Overlay styles
├── popup/
│   ├── popup.html
│   ├── popup.js
│   └── popup.css
├── lib/
│   └── api-client.js          # Backend API wrapper
└── assets/
    └── icons/                 # Extension icons
```

---

## 🧪 Testing

### **Test Sites**

1. **Gmail** - Compose email
2. **LinkedIn** - Create post
3. **Google Docs** - New document
4. **GitHub** - Comment on issue
5. **Any website** - Text input

### **Expected Behavior**

1. Type in text field → N-gram chips appear
2. Pause typing → LLM sentence appears
3. Press Tab → Suggestion inserted
4. Press Esc → Overlay dismissed

---

## 🎨 UI Design

- **Glassmorphism** - Frosted glass effect
- **Gradient backgrounds** - Blue to purple
- **Smooth animations** - 200ms transitions
- **Intelligent positioning** - Below/above cursor
- **Responsive** - Adapts to screen size

---

## 🔧 Configuration

### **Backend URL**

Default: `http://localhost:8000`

Change in popup → Settings tab

### **Authentication**

Required for personalized suggestions:

- Email
- Password

Optional: Works in guest mode without login

---

## 🐛 Troubleshooting

### **No suggestions appearing?**

1. Check backend is running: `curl http://localhost:8000/health`
2. Check extension console (Inspect popup → Console)
3. Verify backend URL in settings
4. Try logging in

### **Overlay not positioning correctly?**

- Refresh page
- Check for CSS conflicts with site styles

### **Shortcuts not working?**

- Check if site has conflicting shortcuts
- Try in different text field

---

## 🔒 Privacy

- Text sent to backend only when typing
- No data stored locally (except settings)
- Session-based STM (deleted on logout)
- Clear all data: Popup → Privacy → Clear All Data

---

## 📝 Development

### **Modify Content Scripts**

Edit files in `content/` → Reload extension

### **Modify Popup**

Edit files in `popup/` → Close and reopen popup

### **Modify Background**

Edit `background/service-worker.js` → Reload extension

### **Debug**

- Content scripts: Inspect page → Console
- Background: `chrome://extensions/` → Inspect service worker
- Popup: Right-click extension icon → Inspect popup

---

## 🚢 Production Build

1. **Remove console.logs**
2. **Minify JavaScript**
3. **Add real icons** (16x16, 32x32, 48x48, 128x128)
4. **Update manifest version**
5. **Zip extension folder**
6. **Upload to Chrome Web Store**

---

## 📚 Resources

- [Chrome Extension Docs](https://developer.chrome.com/docs/extensions/mv3/)
- [Manifest V3 Migration](https://developer.chrome.com/docs/extensions/mv3/intro/)
- [Backend API Docs](http://localhost:8000/docs)

---

## ✅ Checklist

- [x] Manifest V3 configuration
- [x] Content script injection
- [x] DOM monitoring
- [x] Two-section suggestion overlay
- [x] Keyboard shortcuts (Tab, Esc, Ctrl+Arrow, Ctrl+Shift+V/R/P)
- [x] Context extraction (Gmail, LinkedIn, Slack, etc.)
- [x] Floating icon
- [x] Background service worker
- [x] Popup UI (settings, shortcuts, privacy)
- [x] API client integration
- [x] Premium glassmorphism design
- [ ] Icon assets (placeholder)
- [ ] Production build

---

**Status:** ✅ **Core functionality complete - Ready for testing**

**Next Steps:**

1. Add icon assets
2. Test on various websites
3. Collect user feedback
4. Optimize performance
5. Prepare for Chrome Web Store submission
