from playwright.sync_api import sync_playwright

url = "https://guba.eastmoney.com/news,002081,1678857552.html"

with sync_playwright() as p:

    browser = p.chromium.launch(headless=False)

    page = browser.new_page()

    def handle_response(response):

        rurl = response.url

        if "ArticleNewReplyList" in rurl:

            print("\n====================")
            print("URL:")
            print(rurl)

            print("\nMETHOD:")
            print(response.request.method)

            print("\nREQUEST HEADERS:")
            print(response.request.headers)

            print("\nPOST DATA:")
            print(response.request.post_data)

            print("\nRESPONSE HEADERS:")
            print(response.headers)

            try:
                body = response.text()

                print("\nBODY:")
                print(body[:5000])

            except Exception as e:
                print(e)

    page.on("response", handle_response)

    page.goto(url)

    page.wait_for_timeout(15000)

    browser.close()