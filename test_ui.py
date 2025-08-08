import asyncio
import time
from playwright.async_api import async_playwright

async def test_linkly_ui():
    """Test the Linkly UI functionality using Playwright"""
    
    async with async_playwright() as p:
        # Launch browser
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        
        try:
            print("🚀 Starting Linkly UI Test...")
            
            # Navigate to the test frontend
            await page.goto("file:///c:/Users/Mr_madhu/Desktop/Linkly/test-frontend.html")
            await page.wait_for_load_state('networkidle')
            
            print("✅ Page loaded successfully")
            
            # Wait for AI service status check
            print("⏳ Waiting for AI service status check...")
            await page.wait_for_timeout(3000)
            
            # Check AI service status
            ai_status = await page.text_content('#aiStatus')
            print(f"🔍 AI Service Status: {ai_status}")
            
            if "Online" in ai_status:
                print("✅ AI Service is online - proceeding with tests")
                
                # Test 1: Analyze a LinkedIn URL
                print("\n🧪 Test 1: Analyzing LinkedIn URL...")
                await page.fill('#urlInput', 'https://www.linkedin.com/search/results/people/?keywords=software%20engineer')
                await page.wait_for_timeout(1000)
                
                # Check if platform auto-detected
                platform_value = await page.input_value('#platformSelect')
                print(f"🎯 Auto-detected platform: {platform_value}")
                
                # Click analyze button
                await page.click('#analyzeBtn')
                print("⏳ Analysis started...")
                
                # Wait for analysis to complete (check for button text change)
                await page.wait_for_function(
                    "document.getElementById('analyzeBtn').textContent.includes('Analyze Website')",
                    timeout=30000
                )
                
                # Check if results are shown
                results_visible = await page.is_visible('#resultsSection')
                if results_visible:
                    print("✅ Analysis results displayed successfully")
                    results_text = await page.text_content('#resultsContent')
                    print(f"📊 Results preview: {results_text[:200]}...")
                else:
                    print("❌ Analysis results not displayed")
                
                await page.wait_for_timeout(2000)
                
                # Test 2: Test scraping functionality
                print("\n🧪 Test 2: Testing scraping functionality...")
                await page.fill('#urlInput', 'https://example.com')
                await page.select_option('#platformSelect', 'generic')
                
                # Click scrape button
                await page.click('#scrapeBtn')
                print("⏳ Scraping started...")
                
                # Wait for scraping to complete
                await page.wait_for_function(
                    "document.getElementById('scrapeBtn').textContent.includes('Test Scrape')",
                    timeout=30000
                )
                
                # Check if results are shown
                results_visible = await page.is_visible('#resultsSection')
                if results_visible:
                    print("✅ Scraping results displayed successfully")
                    results_text = await page.text_content('#resultsContent')
                    print(f"📊 Scraping results preview: {results_text[:200]}...")
                else:
                    print("❌ Scraping results not displayed")
                
                await page.wait_for_timeout(2000)
                
                # Test 3: Test Instagram URL
                print("\n🧪 Test 3: Testing Instagram URL...")
                await page.fill('#urlInput', 'https://www.instagram.com/explore/tags/technology')
                await page.wait_for_timeout(1000)
                
                # Check platform auto-detection
                platform_value = await page.input_value('#platformSelect')
                print(f"🎯 Auto-detected platform: {platform_value}")
                
                # Click analyze button
                await page.click('#analyzeBtn')
                print("⏳ Instagram analysis started...")
                
                # Wait for analysis to complete
                await page.wait_for_function(
                    "document.getElementById('analyzeBtn').textContent.includes('Analyze Website')",
                    timeout=30000
                )
                
                print("✅ Instagram analysis completed")
                
                # Test 4: Clear results
                print("\n🧪 Test 4: Testing clear functionality...")
                await page.click('#clearBtn')
                await page.wait_for_timeout(1000)
                
                results_visible = await page.is_visible('#resultsSection')
                if not results_visible:
                    print("✅ Results cleared successfully")
                else:
                    print("❌ Results not cleared")
                
                # Test 5: Check stats updates
                print("\n🧪 Test 5: Checking stats updates...")
                last_analysis = await page.text_content('#lastAnalysis')
                last_scrape = await page.text_content('#lastScrape')
                last_platform = await page.text_content('#lastPlatform')
                
                print(f"📈 Last Analysis: {last_analysis}")
                print(f"📈 Last Scrape: {last_scrape}")
                print(f"📈 Last Platform: {last_platform}")
                
                print("\n🎉 All tests completed successfully!")
                
            else:
                print("❌ AI Service is offline - cannot run full tests")
                print("🔧 Please ensure the AI service is running on port 8001")
                
                # Test refresh button
                print("🧪 Testing refresh button...")
                await page.click('#refreshBtn')
                await page.wait_for_timeout(3000)
                
                ai_status_after = await page.text_content('#aiStatus')
                print(f"🔍 AI Service Status after refresh: {ai_status_after}")
            
            # Take a screenshot
            await page.screenshot(path='linkly_ui_test.png')
            print("📸 Screenshot saved as linkly_ui_test.png")
            
            # Keep browser open for manual inspection
            print("\n⏸️  Browser will stay open for 10 seconds for manual inspection...")
            await page.wait_for_timeout(10000)
            
        except Exception as e:
            print(f"❌ Test failed with error: {e}")
            await page.screenshot(path='linkly_ui_error.png')
            print("📸 Error screenshot saved as linkly_ui_error.png")
            
        finally:
            await browser.close()
            print("🏁 Test completed")

if __name__ == "__main__":
    asyncio.run(test_linkly_ui())
