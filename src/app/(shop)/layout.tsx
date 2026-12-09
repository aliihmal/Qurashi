import { Header } from "@/components/storefront/header";
import { Footer } from "@/components/storefront/footer";
import { ChatWidget } from "@/components/chat/chat-widget";

export default function ShopLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <Header />
      <main className="flex-1">{children}</main>
      <Footer />
      <ChatWidget />
    </>
  );
}
