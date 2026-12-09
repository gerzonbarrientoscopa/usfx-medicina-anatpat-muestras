import { Toaster as Sonner, toast } from "sonner";

const Toaster = ({ className, ...props }) => {
  return (
    <Sonner
      theme="light"
      className={["toaster group", className].filter(Boolean).join(" ")}
      toastOptions={{
        classNames: {
          toast:
            "group toast rounded-sm border border-[#e2dfd8] bg-[#fffefa] text-[#28333b] shadow-lg",
          description: "text-[#777c7b]",
          success: "border-l-4 border-l-emerald-600",
          error: "border-l-4 border-l-[#a33a3a]",
          warning: "border-l-4 border-l-amber-500",
          info: "border-l-4 border-l-sky-700",
          actionButton: "bg-[#7d2d3b] text-white",
          cancelButton: "bg-[#f5f4f1] text-[#28333b]",
        },
      }}
      {...props}
    />
  );
};

export { Toaster, toast };
