/**
 * Bridge file for the Ostade Android/iOS app
 * Connects the React frontend with native Capacitor features.
 */

// Export for Capacitor to use
window.Ostade = {
  // App configuration
  name: "Ostade",
  version: "1.1.0",
  description: "Lawyers' network platform",

  // API base URL - set to your machine's LAN IP running the Ostade backend,
  // e.g. http://192.168.1.15:9876 or http://10.0.0.5:9876
  baseUrl: "http://127.0.0.1:9876",

  // Initialize the app
  init: function () {
    console.log("Ostade app initialized");
    // Check if Capacitor is available
    if (window.Capacitor && window.Capacitor.isPluginAvailable("Network")) {
      // Could detect network state here
    }
  },

  // Check user login status
  getUser: function () {
    // Would integrate with Capacitor Auth
    return null;
  },

  // Login/Logout
  login: function () {
    // Would integrate with Capacitor Auth
    return Promise.reject(new Error("Not implemented in bridge"));
  },

  logout: function () {
    // Would integrate with Capacitor Auth
    return Promise.resolve();
  },

  // Call the backend API
  api: function (endpoint, method, data) {
    const url = this.baseUrl + endpoint;
    const options = {
      method: method || "GET",
      headers: { "Content-Type": "application/json" },
      body: data ? JSON.stringify(data) : undefined,
    };
    return fetch(url, options)
      .then((response) => response.json())
      .catch((error) => {
        console.error("API error:", error);
        return null;
      });
  },
};
