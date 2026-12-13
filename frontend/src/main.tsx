import { createRoot } from 'react-dom/client';
import { IconContext } from '@phosphor-icons/react/dist/lib/context';
import App from './App';
import './index.css';

const root = document.getElementById('root');

if (!root) {
  throw new Error('Missing RationSmart root element');
}

createRoot(root).render(
  <IconContext.Provider value={{ weight: 'regular' }}>
    <App />
  </IconContext.Provider>,
);
