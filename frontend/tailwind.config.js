/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        app: {
          bg: '#0B0B0B',
          panel: '#121212',
          panelHover: '#181818',
          rowAlt: '#161616',
          border: '#2A2A2A',
          amber: '#FF9F1A',
          amberLight: '#FFB84D',
          data: '#EDEDED',
          muted: '#8A8A8A',
          green: '#00D26A',
          red: '#FF3B30',
          blue: '#2D9CFF',
          highlight: '#1E293B',
        }
      },
      fontFamily: {
        sans: ['Inter', '-apple-system', 'BlinkMacSystemFont', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'monospace'],
      },
      fontSize: {
        base: ['13px', '1.4'],
        sm: ['12px', '1.3'],
        xs: ['11px', '1.2'],
        lg: ['15px', '1.4'],
        xl: ['18px', '1.3'],
        '2xl': ['22px', '1.2'],
      },
      borderRadius: {
        DEFAULT: '2px',
        sm: '2px',
        md: '2px',
      }
    },
  },
  plugins: [],
}
