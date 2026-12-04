
import json
import time
import uuid
from pathlib import Path

from playwright.async_api import async_playwright

from app.core.config import settings


# Manages browser test execution, screenshots, and execution results.
class PlaywrightService:

    # Initializes the artifact directory and in-memory execution storage.
    def __init__(self):
        self.artifact_dir = Path(settings.ARTIFACT_DIR) / "playwright"
        self.artifact_dir.mkdir(parents=True, exist_ok=True)
        self.executions = {}

    # Executes an approved browser workflow and records its outcome.
    async def execute_test(self, test_case: str) -> dict:
        execution_id = str(uuid.uuid4())
        start_time = time.time()
        browser = None

        result = {
            "execution_id": execution_id,
            "test_case": test_case,
            "status": "failed",
            "message": "",
            "duration_seconds": 0,
            "screenshot_path": None,
        }

        try:
            scenario = json.loads(test_case)

            if scenario.get("scenario") != "sauce_demo_login":
                raise ValueError(
                    "Only the approved sauce_demo_login scenario is supported."
                )

            async with async_playwright() as playwright:
                browser = await playwright.chromium.launch(headless=True)
                page = await browser.new_page()

                await page.goto(
                    "https://www.saucedemo.com/",
                    wait_until="domcontentloaded",
                    timeout=30000,
                )

                await page.locator('[data-test="username"]').fill(
                    "standard_user"
                )
                await page.locator('[data-test="password"]').fill(
                    "secret_sauce"
                )
                await page.locator('[data-test="login-button"]').click()

                # Validates that login navigates to the products page.
                await page.locator(".inventory_list").wait_for(
                    state="visible",
                    timeout=15000,
                )

                result["status"] = "passed"
                result["message"] = (
                    "Login successful. Products page is visible."
                )

        except Exception as error:
            result["message"] = str(error)

            # Preserves browser evidence when the test execution fails.
            if browser:
                try:
                    pages = browser.contexts[0].pages

                    if pages:
                        screenshot_path = (
                            self.artifact_dir / f"{execution_id}.png"
                        )
                        await pages[0].screenshot(path=str(screenshot_path))
                        result["screenshot_path"] = str(screenshot_path)

                except Exception:
                    pass

        finally:
            if browser:
                await browser.close()

            result["duration_seconds"] = round(
                time.time() - start_time, 2
            )
            self.executions[execution_id] = result

        return result

    # Retrieves the stored result associated with an execution ID.
    def get_execution_result(self, execution_id: str) -> dict:
        return self.executions.get(
            execution_id,
            {
                "status": "not_found",
                "message": "Execution ID was not found in this server session.",
            },
        )

    # Returns the failure screenshot when one was captured.
    async def capture_screenshot(self, execution_id: str) -> dict:
        result = self.get_execution_result(execution_id)

        if result.get("status") == "not_found":
            return result

        screenshot_path = result.get("screenshot_path")

        if screenshot_path and Path(screenshot_path).exists():
            return {
                "status": "success",
                "screenshot_path": screenshot_path,
            }

        return {
            "status": "unavailable",
            "message": "No failure screenshot is available for this execution.",
        }


# Shares one service instance across MCP tool calls.
playwright_service = PlaywrightService()
