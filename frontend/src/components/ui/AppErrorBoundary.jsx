import React from 'react';
import { AlertTriangle, RefreshCw } from 'lucide-react';

export default class AppErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  componentDidCatch(error, errorInfo) {
    console.error('AppErrorBoundary caught an error', error, errorInfo);
  }

  handleReload = () => {
    window.location.reload();
  };

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen bg-navy-700 text-white flex items-center justify-center p-6">
          <div className="max-w-lg w-full glass-card-cinematic p-8 text-center border border-red-500/20">
            <div className="w-14 h-14 rounded-2xl bg-red-500/10 mx-auto flex items-center justify-center mb-4">
              <AlertTriangle className="w-7 h-7 text-red-400" />
            </div>
            <h1 className="font-display text-2xl font-bold">Something went wrong</h1>
            <p className="text-sm text-gray-400 mt-2">
              The app recovered safely. Reload once to continue your demo.
            </p>
            <button
              onClick={this.handleReload}
              className="btn-primary mt-5 inline-flex items-center gap-2"
            >
              <RefreshCw className="w-4 h-4" />
              Reload App
            </button>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
