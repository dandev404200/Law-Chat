# BCA Legal Assistant - Frontend

Vue 3 web application for legal document processing and AI-assisted consultation.

## Architecture

### Tech Stack
- **Vue 3** (Composition API)
- **Vue Router** (Page navigation)
- **Pinia** (State management)
- **Tailwind CSS v4** (Styling)
- **Vite** (Build tool)

### Project Structure

```
frontend/
├── src/
│   ├── assets/           # Static assets & global styles
│   │   └── main.css      # Tailwind configuration
│   ├── components/       # Reusable UI components
│   │   ├── Sidebar.vue   # Navigation sidebar
│   │   └── ChatWindow.vue # Chat interface
│   ├── views/            # Page-level components
│   │   ├── MainLayout.vue        # Shared layout with sidebar
│   │   ├── ChatLayout.vue        # Chat page (legacy)
│   │   └── DepositionSummary.vue # Deposition processing workflow
│   ├── services/         # API communication
│   │   └── api.js        # Backend API calls
│   ├── router/           # Route configuration
│   │   └── index.js
│   ├── App.vue           # Root component
│   └── main.js           # Application entry point
├── index.html
├── package.json
└── vite.config.js
```

## Features

### 1. Deposition Summary Workflow
- Upload PDF deposition transcripts
- AI-powered summarization via backend LangGraph agent
- Display results in structured 3-column table:
  - **Page:Line** - Reference location in transcript
  - **Summary** - Concise summary of testimony
  - **Subject** - Auto-generated category

### 2. Chat Assistant (Planned)
- Conversational AI interface for legal queries
- Document-aware Q&A capabilities

## Setup

### Prerequisites
- Node.js >= 20.19.0 or >= 22.12.0
- Backend API running on `http://localhost:8000`

### Installation

1. **Install dependencies:**
   ```bash
   npm install
   # or
   bun install
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` if your backend runs on a different URL:
   ```
   VITE_API_URL=http://localhost:8000
   ```

3. **Start development server:**
   ```bash
   npm run dev
   ```
   
   Frontend will be available at: http://localhost:5173

### Build for Production

```bash
npm run build
```

Preview production build:
```bash
npm run preview
```

## Development

### Available Scripts

- `npm run dev` - Start Vite dev server with hot reload
- `npm run build` - Build for production
- `npm run preview` - Preview production build locally
- `npm run test:unit` - Run Vitest unit tests
- `npm run lint` - Lint and auto-fix code with ESLint

### Code Style

- ESLint configuration with Vue 3 recommended rules
- Composition API with `<script setup>` syntax
- Tailwind CSS for styling (no custom CSS unless necessary)

## Design System

### Color Palette

```css
/* Primary (Navy/Blue) */
--color-primary-dark: #002060   /* Deep Navy */
--color-primary: #103070        /* Royal Blue */
--color-primary-light: #304070  /* Light Blue */

/* Accent */
--color-accent-blue: #0077FF    /* Action Blue */

/* Neutral */
--color-neutral-white: #FFFFFF
--color-neutral-light: #F5F5F5  /* Background */
--color-neutral-dark: #333333   /* Text */
--color-neutral-gray: #E5E7EB   /* Borders */
```

### Typography

- **Headings**: Playfair Display (serif)
- **Body**: Inter (sans-serif)

### Component Guidelines

- Use Tailwind utility classes
- Keep components focused and single-purpose
- Emit events for parent communication
- Use props for configuration

## API Integration

The frontend communicates with the FastAPI backend via the `services/api.js` module.

### Example Usage

```javascript
import { summarizeDeposition } from '@/services/api';

const file = /* PDF File object */;
const result = await summarizeDeposition(file);

// result = {
//   summaries: [
//     {
//       page_line: "4:7-4:12",
//       summary: "Officer introduces himself...",
//       subject: "Preliminary Questions"
//     }
//   ],
//   total_rows: 42
// }
```

## Navigation

The app uses Vue Router with the following routes:

- `/` - Chat Assistant (default)
- `/deposition-summary` - Deposition Summary workflow

The sidebar provides navigation between workflows and maintains context.

## Troubleshooting

### Backend Connection Issues

If you see CORS errors or connection refused:

1. Ensure backend is running: `cd ../backend && python run_api.py`
2. Check `VITE_API_URL` in `.env` matches your backend URL
3. Verify backend CORS settings allow `http://localhost:5173`

### Build Errors

Clear cache and reinstall:
```bash
rm -rf node_modules package-lock.json
npm install
```

## Future Enhancements

- [ ] WebSocket support for streaming LLM responses
- [ ] Chat history persistence (database integration)
- [ ] Multi-document analysis
- [ ] Export results (CSV, PDF)
- [ ] User authentication
- [ ] Mobile-responsive improvements