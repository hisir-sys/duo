export {};
declare global {
  interface Window {
    duoDesktop: {
      platform: string;
      shell: string;
      chooseProjectFolder: () => Promise<string | null>;
      backend: {
        invoke: (method: string, args?: Record<string, unknown>) => Promise<any>;
      };
    };
  }
}
