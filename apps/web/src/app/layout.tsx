import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'Lindner Bid Intelligence',
  description: 'Bid opportunity monitoring and matching platform for Lindner Facades Inc.',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="antialiased bg-gray-50 text-gray-900 font-sans">{children}</body>
    </html>
  );
}
