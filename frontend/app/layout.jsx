import "./globals.css";
import ClientShell from "@/components/ClientShell";

export const metadata = {
  title: "Walmart Gift Concierge",
  description: "Find the perfect gift — preference form, AI concierge, and ranked ideas.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>
        <ClientShell>{children}</ClientShell>
      </body>
    </html>
  );
}
