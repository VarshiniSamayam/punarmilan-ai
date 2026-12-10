import {defineConfig} from '@playwright/test'
export default defineConfig({
 testDir:'./browser-tests',
 use:{baseURL:process.env.PW_BASE_URL||'http://127.0.0.1:8000',channel:process.env.PW_CHANNEL||undefined}
})