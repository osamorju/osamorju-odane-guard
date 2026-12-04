# Odane Guard - browser extension

<p align="center">
  <img alt="Chrome" src="https://img.shields.io/badge/Chrome-Manifest_V3-4285F4?style=flat-square&logo=googlechrome&logoColor=white">
  <img alt="React" src="https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=black">
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-5-3178C6?style=flat-square&logo=typescript&logoColor=white">
  <img alt="Vite" src="https://img.shields.io/badge/Vite-build-646CFF?style=flat-square&logo=vite&logoColor=white">
  <img alt="Tailwind CSS" src="https://img.shields.io/badge/Tailwind_CSS-3-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white">
</p>

Chrome extension that scans the email open in Gmail, Outlook or Yahoo Mail and shows the Odane Guard verdict panel (safety score, threshold and risk factors). Thesis reference: Section 5.4; Appendix B, Figures B2-B3.

## Build and load

```
pnpm install
pnpm extension:build
```

Then open `chrome://extensions`, turn on **Developer mode**, choose **Load unpacked** and select the `dist` folder.

Copied from [OSAMOR19/odaneguard_extension](https://github.com/OSAMOR19/odaneguard_extension) (commit f9f62eb).
