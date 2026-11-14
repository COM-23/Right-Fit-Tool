import React from 'react';

export const metadata = {
  title: 'Right Fit AI Assistant — Learn Overseas',
  description: 'Intelligent Study-Abroad Profiling, Matching & Roadmap Platform',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-50 text-slate-900 antialiased">
        {children}
      </body>
    </html>
  );
}
