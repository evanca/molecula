import { createRoot } from 'react-dom/client';
import { CheckApp } from '../features/check/CheckApp';
import { OnDevicePage } from '../features/on-device/OnDevicePage';
import { localMoleAnalyzer } from '../infrastructure/firebase/local-mole-analyzer';
import { cloudWorry } from '../infrastructure/firebase/cloud-worry';
import './styles.css';

import favicon from '../../../design/logo/molecula-favicon.svg';
const icon = document.createElement('link');
icon.rel = 'icon';
icon.href = favicon;
document.head.append(icon);

const route = new URLSearchParams(location.search);
createRoot(document.getElementById('root')!).render(
  route.has('on-device') ? <OnDevicePage analyzer={localMoleAnalyzer} />
    : <CheckApp analyzer={localMoleAnalyzer} cloud={cloudWorry} />);
