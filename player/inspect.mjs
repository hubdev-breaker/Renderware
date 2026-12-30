import {start} from './main.mjs';
import {createInspector} from '../tools/inspector/panel.mjs';

export function boot(data){return start(data,createInspector)}
