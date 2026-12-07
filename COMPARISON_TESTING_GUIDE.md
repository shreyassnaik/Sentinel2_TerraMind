# Before/After Comparison Feature - Testing Guide

## Quick Start

### 1. Start the Backend Server
```bash
# From project root
python land_cover_api.py
```

Backend should start on `http://localhost:8000`

### 2. Start the Frontend Dev Server
```bash
# From frontend directory
cd frontend
npm run dev
```

Frontend should start on `http://localhost:5173`

### 3. Navigate to Comparison Page
Open browser and visit: `http://localhost:5173/comparison`

---

## Manual Testing Checklist

### ✅ Basic Functionality
- [ ] Page loads without errors
- [ ] Navigation bar shows "Comparison" menu item
- [ ] Clicking "Comparison" navigates to `/comparison`
- [ ] Both images load successfully
- [ ] Loading spinner appears while images load
- [ ] Loading spinner disappears when images loaded

### ✅ Divider Interaction
- [ ] White vertical divider line is visible
- [ ] Circular handle is centered on divider
- [ ] Cursor changes to `ew-resize` on hover over divider
- [ ] Can drag divider left and right with mouse
- [ ] Divider position updates smoothly during drag
- [ ] Percentage indicator updates (e.g., "45% / 55%")
- [ ] Divider cannot go beyond left edge (0%)
- [ ] Divider cannot go beyond right edge (100%)
- [ ] Releasing mouse stops dragging

### ✅ Image Clipping
- [ ] Before image (2020) clips as divider moves right
- [ ] After image (2026) always visible as background
- [ ] Both images remain spatially aligned
- [ ] No gap or overlap at divider position
- [ ] Images maintain proper aspect ratio

### ✅ Touch Support (Mobile/Tablet)
- [ ] Can touch and drag divider on mobile
- [ ] Touch drag is smooth and responsive
- [ ] No unwanted scrolling during drag
- [ ] Touch release stops dragging

### ✅ Visual Elements
- [ ] Aurora gradient background visible at top
- [ ] "Before" label visible (top-left, 2020 date)
- [ ] "After" label visible (top-right, 2026 date)
- [ ] Blue info card with seasonal context visible
- [ ] Instruction bar shows drag instructions
- [ ] Metadata footer shows both observation details
- [ ] Additional info section at bottom visible

### ✅ Responsive Design
- [ ] Page looks good on desktop (1920x1080)
- [ ] Page looks good on laptop (1366x768)
- [ ] Page looks good on tablet (768x1024)
- [ ] Page looks good on mobile (375x667)
- [ ] No horizontal scrollbars
- [ ] Text remains readable at all sizes
- [ ] Images scale appropriately

### ✅ Navigation & Routing
- [ ] Can navigate to Comparison from Overview
- [ ] Can navigate to Comparison from Change Explorer
- [ ] Can navigate back to Overview
- [ ] Can navigate to Alerts from Comparison
- [ ] Can navigate to Analytics from Comparison
- [ ] Can navigate to Reports from Comparison
- [ ] Browser back button works correctly
- [ ] Browser forward button works correctly

### ✅ Error Handling
- [ ] Stop backend server and reload page
- [ ] Error message appears if images fail to load
- [ ] Error message is clear and helpful
- [ ] No console errors (check browser DevTools)

### ✅ Performance
- [ ] Page loads in under 3 seconds
- [ ] Drag interaction is smooth (60fps)
- [ ] No lag when moving divider quickly
- [ ] No memory leaks after repeated drags
- [ ] Images don't re-download on divider move

### ✅ Content Accuracy
- [ ] 2020 label shows "Apr 13, 2020"
- [ ] 2026 label shows "Nov 23, 2026"
- [ ] Seasonal context mentions "April 2020 (pre-monsoon)"
- [ ] Seasonal context mentions "November 2026 (post-monsoon)"
- [ ] Metadata shows correct dates and seasons
- [ ] Scientific disclaimer is visible and clear

### ✅ Existing Features (Regression Test)
- [ ] Overview page still loads correctly
- [ ] Change Explorer map still works
- [ ] Alerts page still loads
- [ ] Analytics page still shows charts
- [ ] Reports page still functions
- [ ] Global Particles background still visible
- [ ] Floating navigation header still works
- [ ] All icons display correctly

---

## Browser Compatibility Testing

### Desktop Browsers
- [ ] Chrome/Edge (latest)
- [ ] Firefox (latest)
- [ ] Safari (latest, macOS only)

### Mobile Browsers
- [ ] Chrome Mobile (Android)
- [ ] Safari Mobile (iOS)
- [ ] Samsung Internet (Android)

---

## Console Errors to Check

Open Browser DevTools (F12) → Console tab

### Expected: No Errors ✅
You should see clean console with no red errors.

### Common Issues to Watch For
- ❌ 404 errors for images → Backend not running
- ❌ CORS errors → Backend CORS not configured
- ❌ React hook errors → Component logic issue
- ❌ Network errors → Backend unreachable

---

## Network Tab Verification

Open Browser DevTools (F12) → Network tab

### Expected Requests
1. `land_cover_2020.png` - Status 200, ~76 KB
2. `land_cover_2026.png` - Status 200, ~79 KB

### Verification Steps
1. Reload page with Network tab open
2. Filter by "Img" or "PNG"
3. Verify both images loaded successfully
4. Check response size matches expected
5. Verify images loaded in under 2 seconds

---

## Accessibility Testing

### Keyboard Navigation
- [ ] Can tab to navigation links
- [ ] Can activate links with Enter key
- [ ] Focus states are visible

### Screen Reader (Optional)
- [ ] Page title is announced
- [ ] Image alt text is descriptive
- [ ] Interactive elements have labels

### Color Contrast
- [ ] Text is readable against backgrounds
- [ ] Labels have sufficient contrast
- [ ] Info card text is legible

---

## Edge Cases to Test

### Slow Network
1. Open DevTools → Network tab
2. Set throttling to "Slow 3G"
3. Reload page
4. Verify loading spinner shows
5. Verify images eventually load

### Very Fast Dragging
1. Drag divider rapidly left and right
2. Verify no visual glitches
3. Verify no lag or stuttering
4. Verify position updates correctly

### Multiple Tabs
1. Open comparison in multiple tabs
2. Interact with divider in each tab
3. Verify no interference between tabs
4. Verify memory usage is reasonable

### Browser Zoom
1. Zoom in to 200%
2. Verify layout doesn't break
3. Verify divider still draggable
4. Zoom out to 50%
5. Verify functionality preserved

---

## Expected User Experience Flow

### Happy Path
1. User clicks "Comparison" in navigation
2. Page loads with loading spinner
3. Images load within 1-2 seconds
4. User sees two date-labeled satellite images
5. User reads seasonal context info card
6. User drags divider to compare areas
7. User observes before/after differences
8. User reads metadata and interpretation guidance
9. User clicks "Change Explorer" to investigate further

---

## Known Limitations (Expected Behavior)

✅ **These are NOT bugs:**
- Cannot zoom into images (by design - static PNGs)
- Cannot pan around (by design - static extent)
- Images are different seasons (documented feature)
- No classified layer overlay (optional future enhancement)
- No download button (future enhancement)
- No keyboard shortcut for divider (future enhancement)

---

## Troubleshooting

### Images Don't Load
**Symptoms**: Error message or blank comparison area

**Check**:
1. Backend server running? (`http://localhost:8000/health`)
2. Images exist? Check `outputs/comparison/` directory
3. CORS enabled? Check backend CORS configuration
4. Network tab shows 404? Check API route

**Fix**: Restart backend server

### Divider Won't Move
**Symptoms**: Divider stuck at 50%

**Check**:
1. Console errors? (F12 → Console)
2. Mouse events firing? (Add console.log)
3. Container ref attached? (React DevTools)

**Fix**: Refresh page, clear cache

### Page Layout Broken
**Symptoms**: Overlapping elements, weird spacing

**Check**:
1. Tailwind CSS loaded? (Check <head>)
2. Browser zoom at 100%?
3. Screen size supported? (Test on desktop)

**Fix**: Hard refresh (Ctrl+Shift+R)

### No Aurora Background
**Symptoms**: Plain white background

**Check**:
1. Aurora component imported?
2. Z-index correct? (should be 0)
3. Console errors?

**Fix**: Check import statement in Comparison.jsx

---

## Success Criteria

### Feature is working correctly if:
✅ All basic functionality tests pass
✅ Divider drags smoothly
✅ Both images visible and aligned
✅ No console errors
✅ Loads in under 3 seconds
✅ Works on desktop and mobile
✅ All existing pages still work (no regressions)

### Feature needs fixes if:
❌ Divider doesn't move
❌ Images don't load
❌ Console shows errors
❌ Layout broken on mobile
❌ Performance is laggy
❌ Existing pages broken

---

## Reporting Issues

If you find bugs during testing:

1. **Document the issue**:
   - What you expected
   - What actually happened
   - Steps to reproduce
   - Browser and OS
   - Console errors (screenshot)

2. **Check if it's a known limitation** (see above)

3. **Try troubleshooting steps** (see above)

4. **Report with details** if still broken

---

## Next Steps After Testing

If all tests pass:
1. ✅ Feature is production-ready
2. Create git commit with changes
3. Push to branch for review
4. Deploy to staging environment
5. Final smoke test on staging
6. Deploy to production

If tests fail:
1. Document failures
2. Prioritize by severity
3. Fix issues
4. Re-test
5. Repeat until all tests pass

---

## Performance Benchmarks

### Expected Performance
- **Page Load**: < 3 seconds
- **Image Load**: < 2 seconds each
- **Drag FPS**: > 55 fps
- **Memory Usage**: < 100 MB
- **Network Transfer**: < 200 KB total

### Measuring Performance
1. Open DevTools → Performance tab
2. Click Record
3. Reload page and interact with divider
4. Stop recording
5. Check metrics:
   - FPS (should be ~60)
   - Main thread activity
   - Memory usage

---

**Testing Priority**: HIGH  
**Estimated Testing Time**: 20-30 minutes  
**Browser Testing Required**: YES  
**Manual Testing Required**: YES (no automated tests)  

**Start Testing Now** 🚀
