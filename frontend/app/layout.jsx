'use client';

import './globals.css';
import { MathJaxContext } from 'better-react-mathjax';

const mathJaxConfig = {
  loader: { load: ['input/tex', 'output/chtml'] },
  tex: {
    inlineMath: [['\\(', '\\)'], ['$', '$']],
    displayMath: [['\\[', '\\]'], ['$$', '$$']],
  },
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <head>
        <title>PDF Question Paper Extractor</title>
        <meta name="description" content="Extract questions, diagrams, and equations from PDF question papers" />
      </head>
      <body>
        <MathJaxContext config={mathJaxConfig}>
          {children}
        </MathJaxContext>
      </body>
    </html>
  );
}
