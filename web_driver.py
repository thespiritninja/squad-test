from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from pathlib import Path
import time
import os
from typing import List, Dict, Any

from interfaces import WebDriverInterface
from config import Config


class SeleniumWebDriver(WebDriverInterface):
    """Selenium implementation following Dependency Inversion Principle."""
    
    def __init__(self, config: Config):
        self.config = config
        self.driver = None
        self.wait = None
        self._setup_driver()
    
    def _setup_driver(self) -> None:
        """Setup Chrome driver with appropriate options."""
        chrome_options = Options()
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        # Set download preferences
        download_dir = str(Path.cwd() / "downloads")
        os.makedirs(download_dir, exist_ok=True)
        prefs = {
            "download.default_directory": download_dir,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True
        }
        chrome_options.add_experimental_option("prefs", prefs)
        
        try:
            # Had to explicitly add system check before installing ChromeDriver
            import platform
            arch = platform.machine().lower()
            
            if arch == 'arm64':
                # For Apple Silicon Macs, try to get ARM64 version
                service = Service(ChromeDriverManager(arch='arm64').install())
            else:
                service = Service(ChromeDriverManager().install())
                
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            
        except Exception as e:
            print(f"ChromeDriver installation failed: {e}")
            print("Trying alternative approach...")
            
            # Fallback: try without specifying architecture
            try:
                service = Service(ChromeDriverManager().install())
                self.driver = webdriver.Chrome(service=service, options=chrome_options)
            except Exception as e2:
                raise RuntimeError(f"Failed to initialize ChromeDriver: {e2}")
        
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        self.driver.implicitly_wait(self.config.implicit_wait)
        self.driver.set_page_load_timeout(self.config.page_load_timeout)
        self.wait = WebDriverWait(self.driver, self.config.download_timeout)
    
    def navigate_to_page(self, url: str) -> bool:
        """Navigate to specified URL with error handling."""
        try:
            print(f"[NAVIGATE] Starting navigation to {url}")
            self.driver.get(url)
            print(f"[NAVIGATE] Page loaded, checking for Cloudflare...")
            self._handle_cloudflare_challenge()
            return True
        except Exception as e:
            print(f"[NAVIGATE] Navigation failed: {e}")
            return False
    
    def _handle_cloudflare_challenge(self) -> None:
        """Handle Cloudflare challenge by waiting for manual user input."""
        try:
            print("[CF] 🚀 Starting Cloudflare challenge detection...")
            
            # Give page time to load
            time.sleep(3)
            
            # Check if Cloudflare challenge is present
            challenge_detected = self._detect_cloudflare_elements()
            
            if challenge_detected:
                print("[CF] ⚠️  Cloudflare challenge detected!")
                print("[CF] 🔒 Manual intervention required.")
                print("[CF] 👤 Please manually complete the Cloudflare challenge:")
                print("[CF] 📋 1. Look for the 'Verify you are human' checkbox")
                print("[CF] 🖱️  2. Click the checkbox to complete verification") 
                print("[CF] ⏳ 3. Wait for the page to load the Squad Health interface")
                print("[CF] ⌨️  4. Press ENTER in this terminal when done")
                
                # Wait for user input
                input("\n[CF] 🔔 Press ENTER after completing the Cloudflare challenge...")
                
                print("[CF] 📋 Verifying challenge completion...")
                
                # Wait and verify the challenge is actually resolved
                # self._wait_for_challenge_resolution()
                
            else:
                print("[CF] ℹ️  No Cloudflare challenge detected")
                
        except Exception as e:
            print(f"[CF] ❌ Cloudflare handling error: {e}")
    
    def _wait_for_challenge_resolution(self) -> None:
        """Wait and verify that the Cloudflare challenge has been resolved."""
        try:
            print("[CF] 🔍 Waiting for challenge resolution verification...")
            
            max_wait_seconds = 60
            check_interval = 2
            max_attempts = max_wait_seconds // check_interval
            
            for attempt in range(max_attempts):
                print(f"[CF] 🔄 Verification attempt {attempt + 1}/{max_attempts}")
                
                if self._is_challenge_resolved():
                    print("[CF] 🎉 Challenge successfully resolved! Squad Health page loaded.")
                    return
                
                print(f"[CF] ⏳ Still waiting for page content to load... ({attempt + 1}/{max_attempts})")
                time.sleep(check_interval)
            
            print("[CF] ⚠️  Warning: Challenge resolution could not be verified within 60 seconds")
            print("[CF] 🔄 Proceeding anyway - the challenge may have been resolved")
            
        except Exception as e:
            print(f"[CF] ❌ Challenge resolution verification error: {e}")
    
    def _detect_cloudflare_elements(self) -> bool:
        """Quick detection of Cloudflare elements."""
        try:
            # Fast selectors based on screenshot
            quick_selectors = [
                "//div[contains(text(), 'Verify you are human by completing')]",
                "//div[contains(text(), 'staging.squadhealth.ai')]",
                "//div[contains(text(), 'needs to review the security')]",
                "//div[contains(@class, 'cf-turnstile')]",
                "//iframe[contains(@src, 'cloudflare')]",
                "//span[contains(text(), 'Cloudflare')]"
            ]
            
            for i, selector in enumerate(quick_selectors):
                try:
                    elements = self.driver.find_elements(By.XPATH, selector)
                    if elements:
                        for j, elem in enumerate(elements):
                            if elem.is_displayed():
                                print(f"[CF] 🎯 Found challenge element {i+1}.{j+1}: {selector}")
                                return True
                except Exception as e:
                    print(f"[CF] ⚠️  Selector {i+1} failed: {e}")
                    continue
            
            return False
            
        except Exception as e:
            print(f"[CF] ❌ Detection error: {e}")
            return False
    
    def _attempt_challenge_solution(self) -> bool:
        """Aggressively attempt to solve the challenge."""
        try:
            print("[CF] 🚀 Attempting automatic challenge solution...")
            
            # Look for all possible interactive elements
            interaction_selectors = [
                "//div[contains(@class, 'main-wrapper')]",
                "//input[@type='checkbox']",
                "//div[@role='checkbox']", 
                "//span[@role='checkbox']",
                "//div[contains(@class, 'cf-turnstile')]",
                "//iframe[contains(@src, 'challenges')]",
                "//iframe[contains(@src, 'cloudflare')]",
                "//label[contains(text(), 'Verify you are human')]"
            ]
            
            for i, selector in enumerate(interaction_selectors):
                try:
                    print(f"[CF] 🔍 Trying interaction selector {i+1}: {selector}")
                    elements = self.driver.find_elements(By.XPATH, selector)
                    
                    if elements:
                        print(f"[CF] 📍 Found {len(elements)} elements for selector {i+1}")
                        
                        for j, element in enumerate(elements):
                            try:
                                if element.is_displayed():
                                    print(f"[CF] 👆 Attempting click on element {i+1}.{j+1}")
                                    
                                    # Handle iframes specially
                                    if element.tag_name == 'iframe':
                                        print(f"[CF] 🖼️  Switching to iframe...")
                                        self.driver.switch_to.frame(element)
                                        
                                        # Look for checkbox inside iframe
                                        iframe_checkboxes = self.driver.find_elements(By.XPATH, "//input[@type='checkbox'] | //div[@role='checkbox']")
                                        if iframe_checkboxes:
                                            for cb in iframe_checkboxes:
                                                if cb.is_displayed():
                                                    print(f"[CF] ✅ Clicking iframe checkbox")
                                                    cb.click()
                                                    time.sleep(1)
                                                    self.driver.switch_to.default_content()
                                                    return True
                                        
                                        self.driver.switch_to.default_content()
                                    else:
                                        # Direct click attempt
                                        print(f"[CF] 🖱️  Direct click attempt")
                                        element.click()
                                        time.sleep(1)
                                        return True
                                        
                            except Exception as click_error:
                                print(f"[CF] ❌ Click failed on element {i+1}.{j+1}: {click_error}")
                                continue
                    else:
                        print(f"[CF] ❌ No elements found for selector {i+1}")
                        
                except Exception as selector_error:
                    print(f"[CF] ❌ Selector {i+1} failed: {selector_error}")
                    continue
            
            print("[CF] ❌ No clickable elements found")
            return False
            
        except Exception as e:
            print(f"[CF] ❌ Solution attempt error: {e}")
            return False
    
    # region Deprecated solve iframe challenges
    def _is_challenge_resolved(self) -> bool:
        """Check if Cloudflare challenge is resolved by looking for Print PDF button across all iframes."""
        try:
            print("[CF] 🔍 Checking if challenge is resolved by searching for Print PDF button...")
            
            # First try the known specific path: iframe[1] → iframe[4] → iframe[9] → button
            if self._search_specific_iframe_path():
                return True
            
            # Fallback: check main content
            if self._search_print_pdf_for_resolution("main content"):
                return True
            
            # Fallback: check all iframes systematically
            return self._search_iframes_for_resolution()
            
        except Exception as e:
            print(f"[CF] ❌ Resolution check error: {e}")
            return False
    
    def _search_specific_iframe_path(self) -> bool:
        """Efficiently search for Print PDF button in the known iframe structure."""
        try:
            print("[CF] 🎯 Using efficient search algorithm for Print PDF button...")
            print("[CF] 📋 Structure: Level 0 (1 iframe) → Level 1 (5 iframes) → Level 2+ (nested iframes)")
            
            # Start from main content
            self.driver.switch_to.default_content()
            
            # Step 1: Navigate to Level 0 iframe (should be 1 iframe)
            level0_iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
            print(f"[CF] 📍 Level 0: Found {len(level0_iframes)} iframe(s)")
            
            if len(level0_iframes) < 1:
                print("[CF] ❌ No Level 0 iframe found")
                return False
            
            print("[CF] 🖼️  Entering Level 0 iframe...")
            self.driver.switch_to.frame(level0_iframes[0])
            
            # Step 2: Navigate to Level 1 (should be 5 iframes)
            level1_iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
            print(f"[CF] 📍 Level 1: Found {len(level1_iframes)} iframe(s)")
            
            if len(level1_iframes) != 5:
                print(f"[CF] ⚠️  Expected 5 iframes at Level 1, found {len(level1_iframes)}")
            
            # Step 3: Search through each of the 5 Level 1 iframes
            for i, level1_iframe in enumerate(level1_iframes):
                try:
                    print(f"[CF] 🔍 Searching Level 1 iframe {i+1}/{len(level1_iframes)}...")
                    self.driver.switch_to.frame(level1_iframe)
                    
                    # Use BFS to search this branch efficiently
                    if self._bfs_search_for_print_pdf(f"L0→L1[{i+1}]", max_depth=10):
                        print(f"[CF] 🎉 Found Print PDF button in Level 1 iframe {i+1}!")
                        return True
                    
                    # Go back to Level 1 to try next iframe
                    self.driver.switch_to.parent_frame()
                    
                except Exception as branch_error:
                    print(f"[CF] ❌ Error in Level 1 iframe {i+1}: {branch_error}")
                    # Try to recover by going back to Level 1
                    try:
                        self.driver.switch_to.parent_frame()
                    except:
                        # If that fails, go back to main and restart from Level 0
                        self.driver.switch_to.default_content()
                        if i < len(level1_iframes) - 1:  # Not the last iframe
                            self.driver.switch_to.frame(level0_iframes[0])
                    continue
            
            # If not found in any Level 1 iframe
            self.driver.switch_to.default_content()
            print("[CF] ❌ Print PDF button not found in any Level 1 iframe branch")
            return False
            
        except Exception as e:
            print(f"[CF] ❌ Efficient search error: {e}")
            self.driver.switch_to.default_content()
            return False
    
    def _bfs_search_for_print_pdf(self, current_path: str, max_depth: int = 10) -> bool:
        """Breadth-First Search for Print PDF button in current iframe context."""
        try:
            print(f"[CF] 🔍 BFS search in {current_path} (max depth: {max_depth})")
            
            # First, check if Print PDF button exists in current context
            if self._search_print_pdf_for_resolution(current_path):
                print(f"[CF] ✅ Found Print PDF button in {current_path}")
                return True
            
            # BFS queue: (iframe_element, path, depth)
            from collections import deque
            queue = deque()
            
            # Add all child iframes to queue
            child_iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
            print(f"[CF] 📍 Found {len(child_iframes)} child iframes in {current_path}")
            
            for i, iframe in enumerate(child_iframes):
                queue.append((iframe, f"{current_path}→[{i+1}]", 1))
            
            # Process queue breadth-first
            while queue and len(queue) > 0:
                current_iframe, path, depth = queue.popleft()
                
                if depth > max_depth:
                    print(f"[CF] ⚠️  Max depth {max_depth} reached, skipping {path}")
                    continue
                
                try:
                    print(f"[CF] 🔍 BFS checking {path} (depth {depth})")
                    self.driver.switch_to.frame(current_iframe)
                    
                    # Check for Print PDF button in this iframe
                    if self._search_print_pdf_for_resolution(path):
                        print(f"[CF] 🎉 Found Print PDF button in {path}!")
                        return True
                    
                    # Add child iframes to queue for next level
                    if depth < max_depth:
                        nested_iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
                        if nested_iframes:
                            print(f"[CF] 📍 Found {len(nested_iframes)} nested iframes in {path}")
                            for j, nested_iframe in enumerate(nested_iframes):
                                queue.append((nested_iframe, f"{path}→[{j+1}]", depth + 1))
                    
                    # Go back to parent for next iteration
                    self.driver.switch_to.parent_frame()
                    
                except Exception as iframe_error:
                    print(f"[CF] ❌ Error in {path}: {iframe_error}")
                    # Try to recover by going back to parent
                    try:
                        self.driver.switch_to.parent_frame()
                    except:
                        # If recovery fails, we'll handle it in the outer try-catch
                        break
                    continue
            
            print(f"[CF] ❌ BFS completed - no Print PDF button found in {current_path} branch")
            return False
            
        except Exception as e:
            print(f"[CF] ❌ BFS search error in {current_path}: {e}")
            return False
    
    def _search_print_pdf_for_resolution(self, context_name: str) -> bool:
        """Search for Print PDF button in current context to confirm resolution."""
        try:
            print(f"[CF] 🔍 Searching for Print PDF in {context_name}...")
            
            # Print PDF button selectors
            print_pdf_selectors = [
                "//button[contains(text(), 'Print PDF')]",
                "//input[@value='Print PDF']",
                "//a[contains(text(), 'Print PDF')]",
                "//button[contains(normalize-space(text()), 'Print PDF')]",
                "//button[contains(text(), 'print pdf')]",
                "//button[contains(text(), 'PRINT PDF')]"
            ]
            
            for i, xpath in enumerate(print_pdf_selectors):
                try:
                    elements = self.driver.find_elements(By.XPATH, xpath)
                    if elements:
                        visible_elements = [elem for elem in elements if elem.is_displayed()]
                        if visible_elements:
                            print(f"[CF] ✅ Found Print PDF button in {context_name}: {xpath} ({len(visible_elements)} elements)")
                            return True
                except Exception as e:
                    print(f"[CF] ⚠️  Print PDF check failed in {context_name}: {e}")
                    continue
            
            print(f"[CF] ❌ No Print PDF button found in {context_name}")
            return False
            
        except Exception as e:
            print(f"[CF] ❌ Print PDF search error in {context_name}: {e}")
            return False
    
    def _search_iframes_for_resolution(self) -> bool:
        """Search all iframes systematically for Print PDF button to confirm resolution."""
        try:
            print("[CF] 🖼️  Searching iframes for Print PDF button...")
            
            # Make sure we're in main content
            self.driver.switch_to.default_content()
            
            # Get all iframes
            iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
            print(f"[CF] 🖼️  Found {len(iframes)} top-level iframes to check")
            
            for i, iframe in enumerate(iframes):
                try:
                    print(f"[CF] 🖼️  Checking iframe {i+1}/{len(iframes)}")
                    self.driver.switch_to.frame(iframe)
                    
                    # Check current iframe
                    if self._search_print_pdf_for_resolution(f"iframe {i+1}"):
                        return True
                    
                    # Check nested iframes
                    if self._search_nested_iframes_for_resolution(f"iframe {i+1}", 1):
                        return True
                    
                    # Switch back to main content
                    self.driver.switch_to.default_content()
                    
                except Exception as iframe_error:
                    print(f"[CF] ❌ Error checking iframe {i+1}: {iframe_error}")
                    self.driver.switch_to.default_content()
                    continue
            
            print("[CF] ❌ Print PDF button not found in any iframe")
            return False
            
        except Exception as e:
            print(f"[CF] ❌ Iframe search error: {e}")
            self.driver.switch_to.default_content()
            return False
    
    def _search_nested_iframes_for_resolution(self, parent_context: str, depth: int, max_depth: int = 3) -> bool:
        """Recursively search nested iframes for Print PDF button."""
        try:
            if depth > max_depth:
                print(f"[CF] ⚠️  Max depth {max_depth} reached in {parent_context}")
                return False
            
            nested_iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
            if not nested_iframes:
                return False
            
            print(f"[CF] 🖼️  Found {len(nested_iframes)} nested iframes in {parent_context} (depth {depth})")
            
            for j, nested_iframe in enumerate(nested_iframes):
                try:
                    context_name = f"{parent_context}.{j+1} (depth {depth})"
                    print(f"[CF] 🖼️  Checking nested iframe {context_name}")
                    
                    self.driver.switch_to.frame(nested_iframe)
                    
                    # Check current nested iframe
                    if self._search_print_pdf_for_resolution(context_name):
                        return True
                    
                    # Recursively check deeper nested iframes
                    if self._search_nested_iframes_for_resolution(context_name, depth + 1, max_depth):
                        return True
                    
                    # Go back to parent iframe
                    self.driver.switch_to.parent_frame()
                    
                except Exception as nested_error:
                    print(f"[CF] ❌ Error in nested iframe {parent_context}.{j+1}: {nested_error}")
                    self.driver.switch_to.parent_frame()
                    continue
            
            return False
            
        except Exception as e:
            print(f"[CF] ❌ Nested iframe search error in {parent_context}: {e}")
            return False
    
    def download_pdf(self, download_path: Path) -> Path:
        """Download PDF by finding and clicking the Print PDF button, handling iframes."""
        try:
            print("[PDF] 🚀 Starting Print PDF button search and download...")
            
            # Quick status check
            time.sleep(2)
            print(f"[PDF] 📍 Current URL: {self.driver.current_url}")
            print(f"[PDF] 📄 Page title: {self.driver.title}")
            
            # Look for Print PDF button with iframe navigation
            if self._find_and_click_print_pdf():
                print("[PDF] ✅ Print PDF button clicked successfully!")
                
                # Wait for download to start
                downloaded_file = self._wait_for_download(download_path)
                if downloaded_file:
                    print(f"[PDF] 🎉 PDF downloaded successfully: {downloaded_file}")
                    return downloaded_file
                else:
                    print("[PDF] ⚠️  Download not detected, trying alternative methods...")
            
            # If Print PDF method fails, try fallback selectors
            print("[PDF] 🔄 Trying fallback download methods...")
            return self._fallback_pdf_download(download_path)
            
        except Exception as e:
            print(f"[PDF] ❌ Download process failed: {e}")
            raise
    
    def _find_and_click_print_pdf(self) -> bool:
        """Find and click the Print PDF button, handling multiple iframe layers."""
        try:
            print("[PDF] 🔍 Searching for Print PDF button across all iframe layers...")
            
            # First, try the known specific path: iframe[1] → iframe[4] → iframe[9] → button
            if self._click_print_pdf_specific_path():
                return True
            
            # Fallback: try in main content
            if self._search_print_pdf_in_context("main content"):
                return True
            
            # Fallback: check all iframes systematically
            return self._search_all_iframes_for_print_pdf()
            
        except Exception as e:
            print(f"[PDF] ❌ Print PDF search error: {e}")
            self.driver.switch_to.default_content()
            return False
    
    def _click_print_pdf_specific_path(self) -> bool:
        """Efficiently search and click Print PDF button in the known iframe structure."""
        try:
            print("[PDF] 🎯 Using efficient search algorithm to find and click Print PDF button...")
            print("[PDF] 📋 Structure: Level 0 (1 iframe) → Level 1 (5 iframes) → Level 2+ (nested iframes)")
            
            # Start from main content
            self.driver.switch_to.default_content()
            
            # Step 1: Navigate to Level 0 iframe (should be 1 iframe)
            level0_iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
            print(f"[PDF] 📍 Level 0: Found {len(level0_iframes)} iframe(s)")
            
            if len(level0_iframes) < 1:
                print("[PDF] ❌ No Level 0 iframe found")
                return False
            
            print("[PDF] 🖼️  Entering Level 0 iframe...")
            self.driver.switch_to.frame(level0_iframes[0])
            
            # Step 2: Navigate to Level 1 (should be 5 iframes)
            level1_iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
            print(f"[PDF] 📍 Level 1: Found {len(level1_iframes)} iframe(s)")
            
            if len(level1_iframes) != 5:
                print(f"[PDF] ⚠️  Expected 5 iframes at Level 1, found {len(level1_iframes)}")
            
            # Step 3: Search through each of the 5 Level 1 iframes
            for i, level1_iframe in enumerate(level1_iframes):
                try:
                    print(f"[PDF] 🔍 Searching Level 1 iframe {i+1}/{len(level1_iframes)}...")
                    self.driver.switch_to.frame(level1_iframe)
                    
                    # Use BFS to search and click in this branch efficiently
                    if self._bfs_search_and_click_print_pdf(f"L0→L1[{i+1}]", max_depth=10):
                        print(f"[PDF] 🎉 Found and clicked Print PDF button in Level 1 iframe {i+1}!")
                        return True
                    
                    # Go back to Level 1 to try next iframe
                    self.driver.switch_to.parent_frame()
                    
                except Exception as branch_error:
                    print(f"[PDF] ❌ Error in Level 1 iframe {i+1}: {branch_error}")
                    # Try to recover by going back to Level 1
                    try:
                        self.driver.switch_to.parent_frame()
                    except:
                        # If that fails, go back to main and restart from Level 0
                        self.driver.switch_to.default_content()
                        if i < len(level1_iframes) - 1:  # Not the last iframe
                            self.driver.switch_to.frame(level0_iframes[0])
                    continue
            
            # If not found in any Level 1 iframe
            self.driver.switch_to.default_content()
            print("[PDF] ❌ Print PDF button not found in any Level 1 iframe branch")
            return False
            
        except Exception as e:
            print(f"[PDF] ❌ Efficient search and click error: {e}")
            self.driver.switch_to.default_content()
            return False
    
    def _bfs_search_and_click_print_pdf(self, current_path: str, max_depth: int = 10) -> bool:
        """Breadth-First Search for Print PDF button and click it in current iframe context."""
        try:
            print(f"[PDF] 🔍 BFS search and click in {current_path} (max depth: {max_depth})")
            
            # First, check if Print PDF button exists in current context
            if self._search_print_pdf_in_context(current_path):
                print(f"[PDF] ✅ Found and clicked Print PDF button in {current_path}")
                return True
            
            # BFS queue: (iframe_element, path, depth)
            from collections import deque
            queue = deque()
            
            # Add all child iframes to queue
            child_iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
            print(f"[PDF] 📍 Found {len(child_iframes)} child iframes in {current_path}")
            
            for i, iframe in enumerate(child_iframes):
                queue.append((iframe, f"{current_path}→[{i+1}]", 1))
            
            # Process queue breadth-first
            while queue and len(queue) > 0:
                current_iframe, path, depth = queue.popleft()
                
                if depth > max_depth:
                    print(f"[PDF] ⚠️  Max depth {max_depth} reached, skipping {path}")
                    continue
                
                try:
                    print(f"[PDF] 🔍 BFS checking {path} (depth {depth})")
                    self.driver.switch_to.frame(current_iframe)
                    
                    # Check for Print PDF button in this iframe and click it
                    if self._search_print_pdf_in_context(path):
                        print(f"[PDF] 🎉 Found and clicked Print PDF button in {path}!")
                        return True
                    
                    # Add child iframes to queue for next level
                    if depth < max_depth:
                        nested_iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
                        if nested_iframes:
                            print(f"[PDF] 📍 Found {len(nested_iframes)} nested iframes in {path}")
                            for j, nested_iframe in enumerate(nested_iframes):
                                queue.append((nested_iframe, f"{path}→[{j+1}]", depth + 1))
                    
                    # Go back to parent for next iteration
                    self.driver.switch_to.parent_frame()
                    
                except Exception as iframe_error:
                    print(f"[PDF] ❌ Error in {path}: {iframe_error}")
                    # Try to recover by going back to parent
                    try:
                        self.driver.switch_to.parent_frame()
                    except:
                        # If recovery fails, we'll handle it in the outer try-catch
                        break
                    continue
            
            print(f"[PDF] ❌ BFS completed - no Print PDF button found in {current_path} branch")
            return False
            
        except Exception as e:
            print(f"[PDF] ❌ BFS search and click error in {current_path}: {e}")
            return False
    
    def _search_all_iframes_for_print_pdf(self) -> bool:
        """Fallback method to search all iframes systematically."""
        try:
            print("[PDF] 🔄 Falling back to systematic iframe search...")
            
            self.driver.switch_to.default_content()
            iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
            print(f"[PDF] 🖼️  Found {len(iframes)} iframes to check")
            
            for i, iframe in enumerate(iframes):
                try:
                    print(f"[PDF] 🖼️  Checking iframe {i+1}/{len(iframes)}")
                    self.driver.switch_to.frame(iframe)
                    
                    if self._search_print_pdf_in_context(f"iframe {i+1}"):
                        return True
                    
                    # Check for nested iframes
                    nested_iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
                    if nested_iframes:
                        print(f"[PDF] 🖼️  Found {len(nested_iframes)} nested iframes in iframe {i+1}")
                        for j, nested_iframe in enumerate(nested_iframes):
                            try:
                                self.driver.switch_to.frame(nested_iframe)
                                if self._search_print_pdf_in_context(f"nested iframe {i+1}.{j+1}"):
                                    return True
                                self.driver.switch_to.parent_frame()
                            except Exception as nested_error:
                                print(f"[PDF] ❌ Nested iframe {i+1}.{j+1} error: {nested_error}")
                                self.driver.switch_to.parent_frame()
                    
                    self.driver.switch_to.default_content()
                    
                except Exception as iframe_error:
                    print(f"[PDF] ❌ Iframe {i+1} error: {iframe_error}")
                    self.driver.switch_to.default_content()
                    continue
            
            print("[PDF] ❌ Print PDF button not found in any iframe")
            return False
            
        except Exception as e:
            print(f"[PDF] ❌ Systematic search error: {e}")
            self.driver.switch_to.default_content()
            return False
    
    def _search_print_pdf_in_context(self, context_name: str) -> bool:
        """Search for Print PDF button in current context (main or iframe)."""
        try:
            print(f"[PDF] 🔍 Searching for Print PDF in {context_name}...")
            
            # Specific selectors for Print PDF button
            print_pdf_selectors = [
                # Direct Print PDF button text
                "//button[contains(text(), 'Print PDF')]",
                "//a[contains(text(), 'Print PDF')]",
                "//input[@value='Print PDF']",
                
                # Case variations
                "//button[contains(text(), 'print pdf')]",
                "//button[contains(text(), 'PRINT PDF')]",
                
                # With extra spaces/characters
                "//button[contains(normalize-space(text()), 'Print PDF')]",
                "//a[contains(normalize-space(text()), 'Print PDF')]",
                
                # Class or ID based
                "//button[contains(@class, 'print')]//text()[contains(., 'PDF')]//parent::*",
                "//button[contains(@id, 'print')]//text()[contains(., 'PDF')]//parent::*",
                
                # Nested span/div with Print PDF
                "//span[contains(text(), 'Print PDF')]//parent::button",
                "//div[contains(text(), 'Print PDF')]//parent::button",
                "//span[contains(text(), 'Print PDF')]//parent::a",
                
                # Generic PDF buttons
                "//button[contains(@class, 'pdf')]",
                "//a[contains(@class, 'pdf')]"
            ]
            
            for i, selector in enumerate(print_pdf_selectors):
                try:
                    elements = self.driver.find_elements(By.XPATH, selector)
                    if elements:
                        print(f"[PDF] 📍 Found {len(elements)} Print PDF candidates in {context_name} with selector {i+1}")
                        
                        for j, element in enumerate(elements):
                            try:
                                if element.is_displayed() and element.is_enabled():
                                    element_text = element.text[:50] if element.text else element.get_attribute('value') or 'No text'
                                    print(f"[PDF] 👆 Clicking Print PDF button {i+1}.{j+1} in {context_name}: {element_text}")
                                    
                                    # Scroll into view and click
                                    self.driver.execute_script("arguments[0].scrollIntoView(true);", element)
                                    time.sleep(1)
                                    
                                    # Try multiple click methods
                                    try:
                                        element.click()
                                        print(f"[PDF] ✅ Standard click successful on Print PDF")
                                    except:
                                        self.driver.execute_script("arguments[0].click();", element)
                                        print(f"[PDF] ✅ JavaScript click successful on Print PDF")
                                    
                                    time.sleep(2)  # Wait for print dialog or download
                                    return True
                                    
                            except Exception as click_error:
                                print(f"[PDF] ❌ Click failed on Print PDF {i+1}.{j+1}: {click_error}")
                                continue
                                
                except Exception as selector_error:
                    print(f"[PDF] ❌ Selector {i+1} error in {context_name}: {selector_error}")
                    continue
            
            print(f"[PDF] ❌ No Print PDF button found in {context_name}")
            return False
            
        except Exception as e:
            print(f"[PDF] ❌ Search error in {context_name}: {e}")
            return False
    
    def _fallback_pdf_download(self, download_path: Path) -> Path:
        """Fallback method to find any PDF download links."""
        try:
            print("[PDF] 🔄 Using fallback PDF download methods...")
            
            self.driver.switch_to.default_content()
            
            fallback_selectors = [
                "//a[contains(@href, '.pdf')]",
                "//a[contains(text(), 'Download')]",
                "//button[contains(text(), 'Download')]",
                "//a[contains(@download, '.pdf')]",
                "//button[contains(text(), 'PDF')]",
                "//a[contains(text(), 'PDF')]"
            ]
            
            for i, selector in enumerate(fallback_selectors, 1):
                try:
                    elements = self.driver.find_elements(By.XPATH, selector)
                    if elements:
                        for j, element in enumerate(elements):
                            if element.is_displayed() and element.is_enabled():
                                element_text = element.text[:50] if element.text else element.get_attribute('href') or 'No text'
                                print(f"[PDF] 👆 Trying fallback element {i}.{j+1}: {element_text}")
                                
                                element.click()
                                time.sleep(2)
                                
                                downloaded_file = self._wait_for_download(download_path)
                                if downloaded_file:
                                    return downloaded_file
                                    
                except Exception as e:
                    continue
            
            raise Exception("No PDF download found with fallback methods")
            
        except Exception as e:
            print(f"[PDF] ❌ Fallback download failed: {e}")
            raise
    
    def _debug_page_content(self) -> None:
        """Debug helper to see what's actually on the page."""
        try:
            print("=== PAGE DEBUG INFO ===")
            print(f"Current URL: {self.driver.current_url}")
            print(f"Page title: {self.driver.title}")
            
            # Check for common elements
            common_elements = ["//a", "//button", "//input", "//form"]
            for element_type in common_elements:
                elements = self.driver.find_elements(By.XPATH, element_type)
                print(f"Found {len(elements)} {element_type} elements")
                
            # Print some page source (limited)
            page_source = self.driver.page_source[:1000]
            print(f"Page source preview: {page_source}")
            print("=== END DEBUG INFO ===")
            
        except Exception as debug_error:
            print(f"Debug failed: {debug_error}")
    
    def _switch_to_main_content(self) -> None:
        """Handle random iFrames by switching to main content."""
        try:
            # Switch back to main content first
            self.driver.switch_to.default_content()
            
            # Check for iFrames and switch to the main one
            iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
            for iframe in iframes:
                try:
                    self.driver.switch_to.frame(iframe)
                    # Check if this iframe contains the content we need
                    if self._has_main_content():
                        return
                    self.driver.switch_to.default_content()
                except:
                    self.driver.switch_to.default_content()
                    continue
                    
        except Exception as e:
            print(f"iFrame handling error: {e}")
            self.driver.switch_to.default_content()
    
    def _has_main_content(self) -> bool:
        """Check if current frame has main content."""
        try:
            # Look for form elements or PDF links
            indicators = [
                "//form",
                "//input",
                "//a[contains(@href, '.pdf')]"
            ]
            
            for indicator in indicators:
                if self.driver.find_elements(By.XPATH, indicator):
                    return True
            return False
        except:
            return False
    
    def _wait_for_download(self, download_path: Path, timeout: int = 30) -> Path:
        """Wait for file download to complete."""
        download_dir = download_path.parent
        
        for _ in range(timeout):
            files = list(download_dir.glob("*.pdf"))
            if files:
                # Check if file is completely downloaded (no .crdownload)
                latest_file = max(files, key=os.path.getctime)
                if not str(latest_file).endswith('.crdownload'):
                    return latest_file
            time.sleep(1)
        
        return None
    
    # endregion

    def extract_form_questions(self) -> List[Dict[str, Any]]:
        """Extract form questions dynamically from the page."""
        questions = []
        
        try:
            self._switch_to_main_content()
            
            # Look for various form input types
            input_selectors = [
                "//input[@type='text']",
                "//textarea",
                "//select"
            ]
            
            for selector in input_selectors:
                elements = self.driver.find_elements(By.XPATH, selector)
                
                for element in elements:
                    question_data = self._extract_question_data(element)
                    if question_data:
                        questions.append(question_data)
                        
        except Exception as e:
            print(f"Question extraction failed: {e}")
            
        return questions
    
    def _extract_question_data(self, element) -> Dict[str, Any]:
        """Extract question data from form element."""
        try:
            question_text = ""
            element_id = element.get_attribute("id")
            element_name = element.get_attribute("name")
            placeholder = element.get_attribute("placeholder")
            
            # Try to find associated label
            if element_id:
                try:
                    label = self.driver.find_element(By.XPATH, f"//label[@for='{element_id}']")
                    question_text = label.text
                except NoSuchElementException:
                    pass
            
            # Fall back to placeholder or name
            if not question_text:
                question_text = placeholder or element_name or "Question"
            print(f"[QUESTION] Question text: {question_text}")
            return {
                "element": element,
                "question": question_text,
                "type": element.get_attribute("type") or element.tag_name,
                "id": element_id,
                "name": element_name
            }
            
        except Exception:
            return None
    
    def fill_and_submit_form(self, answers: Dict[str, str]) -> bool:
        """Fill form with answers and submit."""
        try:
            self._switch_to_main_content()
            
            # Fill form fields
            for question_id, answer in answers.items():
                try:
                    element = self.driver.find_element(By.ID, question_id)
                    element.clear()
                    element.send_keys(answer)
                except NoSuchElementException:
                    # Try by name if ID doesn't work
                    try:
                        element = self.driver.find_element(By.NAME, question_id)
                        element.clear()
                        element.send_keys(answer)
                    except NoSuchElementException:
                        print(f"Could not find form field: {question_id}")
                        continue
            
            # Find and click submit button
            submit_selectors = [
                "//button[@type='submit']",
                "//input[@type='submit']",
                "//button[contains(text(), 'Submit')]",
                "//button[contains(text(), 'Send')]"
            ]
            
            for selector in submit_selectors:
                try:
                    submit_btn = self.wait.until(EC.element_to_be_clickable((By.XPATH, selector)))
                    submit_btn.click()
                    return True
                except TimeoutException:
                    continue
                    
            print("Submit button not found")
            return False
            
        except Exception as e:
            print(f"Form submission failed: {e}")
            return False
    
    def close(self) -> None:
        """Close the web driver."""
        if self.driver:
            self.driver.quit()