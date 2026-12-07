from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser=p.chromium.launch_persistent_context(user_data_dir="./user",headless=False)
    page=browser.new_page()
    page.goto("https://www.linkedin.com/jobs/search-results/?currentJobId=4497393937&keywords=full-time%20Project%20Manager%20or%20Product%20Development%20Manager%20or%20Product%20Manager%2C%20remote&origin=PREFERENCES_LANDING&originToLandingJobPostings=4497393937%2C4388388622%2C4497397800&geoId=91000015%2C101452733%2C103644278%2C111795395")
    job_cards = page.locator(
        'xpath=//div[@role="button" and starts-with(@componentkey, "job-card-component-ref-")]'
    )

    # Wait until at least 5 cards are available
    page.wait_for_function("""
        () => document.evaluate(
            '//div[@role="button" and starts-with(@componentkey, "job-card-component-ref-")]',
            document,
            null,
            XPathResult.ORDERED_NODE_SNAPSHOT_TYPE,
            null
        ).snapshotLength >= 5
    """)

    # Extract job details
    for card in job_cards.all():
        print(card.inner_text())


    input("Press Enter to close the browser...")    
    browser.close()


#