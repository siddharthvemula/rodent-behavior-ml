/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_BASE_URL?: string
  readonly VITE_USE_MOCK?: string
  readonly VITE_VIDEO_DEMO_BASE_URL?: string
  readonly VITE_YOUR_VIDEO_ENABLED?: string
  readonly VITE_VIDEO_KEYPOINTS_BASE_URL?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
