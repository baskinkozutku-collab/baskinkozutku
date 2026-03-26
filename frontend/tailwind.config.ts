import type { Config } from 'tailwindcss'

const config: Config = {
  content: [
    './src/pages/**/*.{js,ts,jsx,tsx,mdx}',
    './src/components/**/*.{js,ts,jsx,tsx,mdx}',
    './src/app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        army: {
          green: '#4a5e3a',
          dark: '#2d3a20',
          tan: '#c9b887',
          brown: '#7a5c3a',
        },
        tactical: {
          blue: '#1a3a6e',
          red: '#8b1a1a',
          yellow: '#c8a800',
        }
      },
      fontFamily: {
        mono: ['Courier New', 'monospace'],
      }
    },
  },
  plugins: [],
}
export default config
