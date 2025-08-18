# How to Get RSI Authentication Cookies

## Step-by-Step Instructions

### 1. Open RSI Pledge Store
- Go to: https://robertsspaceindustries.com/pledge/ships
- **Log into your RSI account** (this is crucial!)

### 2. Open Developer Tools
- Press **F12** or right-click and select "Inspect"
- Go to the **Network** tab
- **Clear the network log** (trash can icon)

### 3. Refresh the Page
- Press **F5** to refresh the pledge store page
- Wait for it to fully load

### 4. Find the Main Request
Look for a request to `robertsspaceindustries.com` in the network list:
- It should be the main HTML document request
- Usually at the top of the list
- Status should be 200 (successful)

### 5. Copy the Cookies
- **Right-click** on the main RSI request
- Select **Copy** → **Copy as cURL (bash)**
- This will copy a long command

### 6. Extract Cookie Header
From the cURL command, find the line that starts with:
```
-H 'Cookie: 
```

Copy everything between the quotes after "Cookie: "

It should look something like:
```
Rsi-Token=abcd1234...; _rsi_device=efgh5678...; _ga=GA1.2.123456...
```

### 7. Send Me the Cookie String
Just paste the cookie string (without the "Cookie: " part) and I'll add it to your environment.

## What We Need
The cookie string contains:
- **Rsi-Token**: Your session token
- **_rsi_device**: Device identifier  
- **Other cookies**: Session and tracking data

This will allow the scraper to access the full pledge store with proper authentication.