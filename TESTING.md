# Testing Guide - Deposition Summary Workflow

This guide walks through testing the complete deposition summary workflow from frontend to backend.

## Prerequisites

### 1. Backend Setup

Ensure the backend is running:

```bash
cd backend
python run_api.py
```

Backend should be available at: http://localhost:8000

Verify with health check:
```bash
curl http://localhost:8000/health
```

Expected response:
```json
{"status": "healthy"}
```

### 2. Frontend Setup

Ensure the frontend is running:

```bash
cd frontend
npm run dev
```

Frontend should be available at: http://localhost:5173

## Test Workflow

### Step 1: Access the Application

1. Open browser to http://localhost:5173
2. You should see the main layout with:
   - Sidebar on the left (BCA branding)
   - Chat Assistant view (default page)

### Step 2: Navigate to Deposition Summary

1. Click **"Deposition Summary"** in the sidebar navigation
2. URL should change to http://localhost:5173/deposition-summary
3. You should see:
   - Header: "Deposition Summary"
   - Upload section with "Select PDF File" button
   - Empty state message: "No Summary Generated Yet"
   - Single column layout (no PDF viewer yet)

### Step 3: Upload a PDF

1. Click **"Select PDF File"** button
2. Choose a PDF deposition transcript from your file system
   - Test file: `backend/data/input/ronald_bonadurer_deposition_transcript.pdf`
3. Verify the selected file appears with:
   - File name
   - File size in MB

### Step 4: Generate Summary

1. Click **"Generate Summary"** button
2. Button should show:
   - Spinner icon
   - Text changes to "Processing..."
   - Button becomes disabled
3. Wait for processing (typically 10-60 seconds depending on PDF size)

### Step 5: Review Results

Once processing completes, you should see:

1. **2-column layout appears**:
   - **Left side**: Summary table (60% width)
   - **Right side**: PDF viewer (40% width)

2. **Summary Table** (left column) with:
   - **Page:Line** column - Blue clickable links (e.g., "4:7-4:12")
   - **Summary** column - Main content
   - **Subject** column - Colored category badges
   - "Clear Results" button in header

3. **PDF Viewer** (right column) with:
   - PDF document displayed
   - Page navigation controls (prev/next, page input)
   - Filename shown in header
   - Scroll capability

4. Each table row should have:
   - Clickable page:line references
   - Readable summaries (2-4 sentences)
   - Categorized subjects (e.g., "Preliminary Questions", "Incident Timeline")

### Step 6: Test Citation Linking

1. **Click on any Page:Line link** in the table (e.g., "5:12-6:20")
2. Expected behavior:
   - PDF viewer jumps to page 5
   - Yellow highlight appears on the cited line range
   - If range spans multiple pages, highlight continues across pages
3. **Click on a different citation**
   - Previous highlight should disappear
   - New highlight appears at the new location
   - PDF jumps to the new page

### Step 7: Test PDF Navigation

1. **Use page controls** in PDF viewer:
   - Click "Previous Page" button
   - Click "Next Page" button
   - Type a page number and press Enter
2. **Scroll through PDF** independently
3. **Click citations again** - PDF should jump back to cited locations

### Step 8: Test Clear Results

1. Click **"Clear Results"** button in table header
2. Results table should disappear
3. PDF viewer should disappear
4. File selection should be cleared
5. You should see the upload section again

## Error Testing

### Test 1: Invalid File Type

1. Try uploading a non-PDF file (e.g., .txt, .docx)
2. Expected: Error message appears: "Please select a valid PDF file"

### Test 2: Backend Offline

1. Stop the backend server
2. Try to generate a summary
3. Expected: Error message with connection details

### Test 3: Invalid PDF

1. Upload a corrupted or non-deposition PDF
2. Expected: Error message from backend (e.g., "Failed to extract text from PDF")

## UI/UX Testing

### Sidebar Navigation

- [ ] Sidebar shows "Chat Assistant" and "Deposition Summary" links
- [ ] Current page is highlighted in blue
- [ ] Clicking links navigates correctly
- [ ] Sidebar can be collapsed/expanded
- [ ] BCA branding is visible

### 2-Column Layout (After Processing)

- [ ] Layout switches from single column to 2-column after processing
- [ ] Summary table on left (approximately 60% width)
- [ ] PDF viewer on right (approximately 40% width)
- [ ] Both columns are scrollable independently
- [ ] Border between columns is visible

### PDF Viewer Functionality

- [ ] PDF loads and displays correctly
- [ ] Page navigation controls work (prev/next/jump)
- [ ] Current page number updates correctly
- [ ] Total page count is accurate
- [ ] PDF is scrollable within its container
- [ ] Filename displays in PDF viewer header

### Citation Linking

- [ ] Page:Line cells are styled as clickable links (blue, underlined on hover)
- [ ] Clicking a citation jumps to correct page in PDF
- [ ] Yellow highlight appears on cited text
- [ ] Only one highlight visible at a time (previous clears)
- [ ] Multi-page citations highlight correctly (e.g., 5:12-6:20)
- [ ] Clicking same citation multiple times works consistently

### Loading States

- [ ] Processing button shows spinner
- [ ] Button is disabled during processing
- [ ] No duplicate submissions possible

### Error Handling

- [ ] Error messages are clear and actionable
- [ ] Errors don't crash the application
- [ ] User can recover from errors

## API Testing (Manual)

### Test Backend Directly

```bash
# Test with sample deposition
curl -X POST "http://localhost:8000/api/summarize-deposition" \
  -F "file=@backend/data/input/ronald_bonadurer_deposition_transcript.pdf" \
  | jq .
```

Expected response structure:
```json
{
  "summaries": [
    {
      "page_line": "4:7-4:8",
      "summary": "Officer Bonadurer introduces himself...",
      "subject": "Preliminary Questions",
      "is_significant_objection": false
    }
  ],
  "total_rows": 42
}
```

### Test Error Responses

```bash
# Test with invalid file
curl -X POST "http://localhost:8000/api/summarize-deposition" \
  -F "file=@README.md"
```

Expected: 400 error with detail message

## Performance Testing

### Metrics to Monitor

1. **Upload time**: Should be near-instant for files < 10MB
2. **Processing time**: 
   - Small deposition (< 50 pages): 10-30 seconds
   - Medium deposition (50-200 pages): 30-90 seconds
   - Large deposition (> 200 pages): 90-180 seconds
3. **UI responsiveness**: No freezing during processing

### Browser Console

Check for:
- No JavaScript errors
- No failed network requests (except intentional error tests)
- No CORS issues

## Checklist: Complete Workflow Test

- [ ] Backend is running and healthy
- [ ] Frontend is running and accessible
- [ ] Can navigate to Deposition Summary page
- [ ] Can select a PDF file
- [ ] File information displays correctly
- [ ] Generate Summary button works
- [ ] Loading state appears during processing
- [ ] Layout switches to 2-column after processing
- [ ] Summary table displays on left with correct data
- [ ] PDF viewer displays on right with uploaded PDF
- [ ] All 3 table columns render properly
- [ ] Page:line references are clickable links
- [ ] Clicking citations jumps to correct PDF page
- [ ] Yellow highlights appear on cited line ranges
- [ ] Only one highlight active at a time
- [ ] Multi-page citations work correctly
- [ ] PDF navigation controls work
- [ ] Page:line references are accurate
- [ ] Summaries are readable and relevant
- [ ] Subject categories make sense
- [ ] Clear Results button works
- [ ] Can process multiple files in sequence
- [ ] Error handling works for invalid inputs
- [ ] Sidebar navigation works
- [ ] No console errors

## Known Issues / Limitations

1. **Large files**: PDFs > 200 pages may take several minutes to process
2. **Token limits**: Very large depositions may be chunked (handled automatically)
3. **Browser compatibility**: Tested on Chrome/Firefox/Safari (latest versions)
4. **File size**: No explicit limit, but recommend < 50MB for best performance
5. **Line highlighting**: Currently highlights by searching for line number patterns - may not be pixel-perfect
6. **Multi-page highlights**: Highlighting across page boundaries requires scrolling to see full range
7. **PDF rendering**: Large PDFs may take a moment to render in the viewer

## Troubleshooting

### "Failed to process deposition"

- Check backend logs for detailed error
- Verify PDF is a valid deposition transcript
- Ensure OpenAI API key is set in backend

### "Connection refused" or CORS errors

- Verify backend is running on port 8000
- Check `VITE_API_URL` in frontend `.env`
- Ensure backend allows CORS from `http://localhost:5173`

### Results table is empty

- Check browser console for errors
- Verify API response contains `summaries` array
- Check network tab for response data

### PDF viewer not showing

- Verify PDF file is still selected after processing
- Check browser console for PDF loading errors
- Ensure `@tato30/vue-pdf` is installed correctly
- Check that PDF file is valid and not corrupted

### Citations not jumping to correct page

- Verify page:line format matches expected pattern (e.g., "5:12-6:20")
- Check browser console for parsing errors
- Ensure PDF has correct page numbering

### Highlights not appearing

- Check that line numbers exist in the PDF
- Verify highlight text pattern is being generated
- Look for yellow highlight styling in browser dev tools

### Slow processing

- Normal for large depositions
- Check backend logs for progress
- Verify OpenAI API is responding

## Next Steps

After successful testing:

1. Test with various deposition formats and page numbering styles
2. Test with edge cases (very short/long depositions, multi-page citations)
3. Improve line highlighting accuracy (coordinate-based vs text-based)
4. Performance optimization for large PDFs
5. Add keyboard shortcuts (arrow keys for page navigation)
6. Add zoom controls for PDF viewer
7. Add download/print functionality
8. Add unit tests for components
9. Add E2E tests with Playwright/Cypress
10. Consider adding annotation/note-taking features