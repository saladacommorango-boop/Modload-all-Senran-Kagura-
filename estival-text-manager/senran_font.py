# -*- coding: utf-8 -*-
"""Font adapter for Senran Kagura Estival Versus and Burst Re:Newal.

Uses the thoroughly-tested CAT-independent BIN/LDS codecs from burst_font.
No bundled game resources. The game selector is a strict safety boundary: an
Estival font cannot be written with the Burst mode (or vice-versa).
"""
from __future__ import annotations
from pathlib import Path
from datetime import datetime
import os
import struct
import io
from PIL import Image
from burst_font import (BurstFont, FontError, parse_bin, code, key, uv, dds_image, rgba_dds, parse_lds, write_bin)

PROFILES = {
    'Burst Re:Newal': ('00', '00a', '01', '02'),
    'Estival Versus': ('00', '01', '02'),
}
FONT_SUBDIR = Path('GameData/Localize/EN/system/font')

def profile_names(game):
    if game not in PROFILES:
        raise FontError('Escolha Burst Re:Newal ou Estival Versus.')
    return PROFILES[game]

def locate_font_directory(root, game, name='00'):
    """Accept game root OR the specific folder containing the font files."""
    if not str(root).strip():
        raise FontError('Escolha a pasta principal do jogo ou a pasta que contém os BIN/LDS.')
    profile_names(game)
    if name not in PROFILES[game]:
        raise FontError(f'Fonte {name} não disponível para {game}.')
    root = Path(root).expanduser().resolve()
    directories = [root, root / FONT_SUBDIR,
        root / 'GameData' / 'Localize' / 'EN' / 'System' / 'Font',
        root / 'GameData' / 'Localize' / 'EN' / 'Binary' / 'font',
        root / 'GameData' / 'Localize' / 'EN' / 'Binary' / 'Font',
        root / 'GameData' / 'system' / 'font' / 'E',
        root / 'gamedata' / 'system' / 'font' / 'E',
        root / 'GameData' / 'Localize' / 'E' / 'system' / 'font',
        root / 'system' / 'font' / 'E', root / 'system' / 'font', root / 'font']
    for folder in directories:
        if (folder / f'binary_win_{name}.bin').is_file() and (folder / f'fontImage_win_{name}.lds').is_file():
            return folder.resolve()
    raise FontError('Não achei o par BIN/LDS dessa fonte. Selecione diretamente a pasta que contém binary_win_00.bin e fontImage_win_00.lds.')

def check_profile(bin_data, game, label):
    """Identify the game's observed font profiles without rejecting valid expansions.

    V12 rejected every expanded English Burst font once the total exceeded 899
    glyphs, even though it was created by the editor. That ceiling is NOT a
    property of the game format. Original cell metrics distinguish these
    resources far more reliably; the Chinese Burst font is a special case.
    Any unknown profile is still rejected. This is not a generic BIN loader.
    """
    p = parse_bin(bin_data)
    n = len(p['records'])
    metric = (p['cell_w'], p['cell_h'])
    if game == 'Burst Re:Newal':
        known = {'00': (24, 29), '00a': (32, 38),
                 '01': (64, 75), '02': (48, 56)}
        chinese_00 = (label == '00' and metric == (24, 24)
                      and 3249 <= n <= 15000 and 9 <= p['groups'] <= 64
                      and all(g[3] == 361 for g in p['ranges'][:8]))
        normal = (label in known and metric == known[label]
                  and 100 <= n <= 15000 and p['groups'] <= 64)
        if not (normal or chinese_00):
            raise FontError(f'Fonte {label} com {n} registros e células {metric}; '
                            'não corresponde a um perfil Burst conhecido.')
    elif game == 'Estival Versus':
        # Font families observed in real Estival assets:
        # - compact English E localization (166 / 165 / 186 glyphs),
        #   32x38 / 64x77 / 48x58 cells respectively;
        # - earlier large multi-page sets used during the JP/PT-BR work.
        # Bounds below are for guarded identification, NOT a cap on growth.
        compact = {'00': ((32, 38), 2, 150),
                   '01': ((64, 77), 5, 150),
                   '02': ((48, 58), 3, 150)}
        large = {'00': {(24, 24), (32, 32)},
                 '01': {(64, 64)}, '02': {(48, 48)}}
        c = compact.get(label)
        compact_ok = bool(c and metric == c[0] and c[2] <= n <= 15000
                          and c[1] <= p['groups'] <= 64)
        large_ok = (label in large and metric in large[label]
                    and 900 <= n <= 15000 and p['groups'] <= 64)
        # All known alphabet tables include the basic Latin menu characters;
        # this avoids accepting a random binary with matching cell metrics.
        codes = set(map(code, p['records']))
        latin_signature = {32, 65, 97}.issubset(codes)
        if not ((compact_ok or large_ok) and latin_signature):
            raise FontError(f'Fonte {label} com {n} registros, {p["groups"]} grupos '
                            f'e células {metric}; não corresponde a um perfil Estival conhecido. '
                            'Verifique se escolheu a pasta e o jogo corretos.')
    else:
        raise FontError('Jogo não reconhecido.')
    return n

class SenranFont(BurstFont):
    def __init__(self, bin_data, lds_data, label, game, folder):
        profile_names(game)
        check_profile(bin_data, game, label)
        if label not in PROFILES[game]: raise FontError('Fonte não incluída no jogo selecionado.')
        super().__init__(bin_data, lds_data, label)
        self.game = game
        self.font_directory = Path(folder).resolve()
        if len(self.sections) != self.font['groups']:
            raise FontError(f'Divergência entre páginas LDS ({len(self.sections)}) e grupos BIN ({self.font["groups"]}).')
        # Both games use the BIN group index to select the physical DDS atlas
        # page. The record's field at offset 8 denotes a layer/virtual page,
        # NOT the DDS page. V9 mistakenly treated it as a page index on Burst,
        # producing accent glyphs from arbitrary symbols and UI icons.
        self._estival_images = [None] * len(self.sections)
        self._estival_images[-1] = self.image
        self._dirty_pages = set()
        # Modo normal: páginas DDS intactas, exceto crescimento 128/256->512.
        # V12/V13: new 512x512 pages verified by the user inside Burst.
        # V14: guarded experimental support for compact English Estival fonts
        # using their native legacy BGRA8 DDS format.
        self.max_atlas_height = 512
        self.extra_pages_enabled = False
        self._reindex_groups()
        # The same physical page mapping is required for preview AND saves.

    def _reindex_groups(self):
        self._groups_by_code = {}
        for g, (_start, _end, idx, n) in enumerate(self.font['ranges']):
            for rec in self.font['records'][idx:idx+n]:
                self._groups_by_code[code(rec)] = g
        if len(self._groups_by_code) != len(self.font['records']):
            raise FontError('Índices de grupo inconsistentes na fonte do jogo.')

    def _estival_page(self, group):
        if self._estival_images[group] is None:
            self._estival_images[group] = dds_image(self.sections[group])
        return self._estival_images[group]

    def get_sprite(self, ch):
        rec = self.lookup.get(ch)
        if rec is None:raise FontError('Caractere ausente: ' + repr(ch))
        g = self._groups_by_code.get(code(rec))
        if g is None:raise FontError('Grupo não encontrado para ' + repr(ch))
        pageimg = self._estival_page(g)
        u0,u1,v0,v1 = uv(rec)
        area = tuple(round(v) for v in (u0*pageimg.width, v0*pageimg.height,
                                         u1*pageimg.width, v1*pageimg.height))
        if area[2] <= area[0] or area[3] <= area[1]:
            raise FontError('Coordenadas UV inválidas para ' + repr(ch))
        return pageimg.crop(area)

    def add_or_replace(self,ch,sprite,base_char=None,allow_replace=False):
        key(ch)
        if ch in self.lookup:
            if not allow_replace:raise FontError('Caractere já presente. Use substituir.')
            rec = self.lookup[ch]; g=self._groups_by_code[code(rec)]
            im = self._estival_page(g)
            u0,u1,v0,v1 = uv(rec)
            area = tuple(round(v) for v in (u0*im.width,v0*im.height,u1*im.width,v1*im.height))
            sw,sh=area[2]-area[0],area[3]-area[1]
            if sw<1 or sh<1:raise FontError('Dimensões inválidas.')
            sprite=sprite.convert('RGBA').resize((sw,sh),Image.Resampling.LANCZOS)
            im.paste(sprite,area[:2])
            self._dirty_pages.add(g);self.edits.append(ch)
            return area[:2]
        self.add_many([(ch,sprite,base_char)])
        return (0,0)

    def add_many(self, entries):
        """Insert new glyphs in either game using BIN group -> DDS page mapping.

        Repack glifos entre os grupos BIN/páginas DDS em ordem de código.
        Normal: sem novas páginas, máximo 512px na última página.
        Experimental Burst/compact English Estival: can add 512×512 pages and BIN groups,
        usando a estrutura encontrada na variante chinesa do próprio jogo.
        """
        entries=list(entries)
        if not entries:return
        keys=set(self.lookup)
        for ch, sprite, model in entries:
            key(ch)
            if ch in keys:raise FontError('Caractere repetido: ' + repr(ch))
            if model not in self.lookup:raise FontError('Letra-modelo não existe: ' + repr(model))
            keys.add(ch)
        # Gather each glyph from the correct DDS page BEFORE redistributing
        # records; never use the record's virtual-layer field as a page index.
        chars_by_code = {key(ch): ch for ch in self.lookup}
        pairs=[]
        for rec in self.font['records']:
            ch = chars_by_code.get(code(rec))
            if ch is None:raise FontError('Não foi possível mapear glifo antigo.')
            pairs.append((code(rec),bytearray(rec),self.get_sprite(ch)))
        for ch, sprite, model in entries:
            rec=bytearray(self.lookup[model])
            struct.pack_into('<I',rec,4,key(ch))
            source=self.get_sprite(model)
            picture=sprite.convert('RGBA')
            if picture.size!=source.size:picture=picture.resize(source.size,Image.Resampling.LANCZOS)
            pairs.append((key(ch),rec,picture))
        pairs.sort(key=lambda p:p[0])
        groups=self.font['groups'];old_counts=[g[3] for g in self.font['ranges']]
        chunk_counts=old_counts[:-1]+[len(pairs)-sum(old_counts[:-1])]
        if chunk_counts[-1]<=0:raise FontError('Grupo final sem registros.')

        def get_layout(g, current):
            old_start=self.font['ranges'][g][2]
            old_rec=self.font['records'][old_start]
            ow=self.get_sprite(chars_by_code[code(old_rec)]).width
            oh=self.get_sprite(chars_by_code[code(old_rec)]).height
            if ow!=oh:raise FontError('Glifo de proporção incomum na página '+str(g+1))
            pitch=ow+2
            nx=(current.width-ow)//pitch+1
            ny=(current.height-oh)//pitch+1
            return ow,pitch,nx,ny

        layouts=[]
        for g in range(groups):
            count=chunk_counts[g]
            current=self._estival_page(g)
            if count<1:raise FontError('Grupo vazio não permitido.')
            ow,pitch,nx,ny=get_layout(g,current)
            h=current.height
            if g==groups-1:
                # Até 512px é o comportamento padrão da versão anterior.
                while count>nx*ny and h<512:
                    h=min(512,max(128,h*2))
                    ny=(h-ow)//pitch+1
            if count>nx*ny and (g!=groups-1 or not self.extra_pages_enabled):
                raise FontError(f'Sem capacidade segura na página {g+1} ({count} exigidos; cabem {nx*ny}). '
                                'Preset não gravado. Ative as páginas adicionais experimentais (Burst) ou restaure os originais.')
            if g==groups-1 and count>nx*ny and self.extra_pages_enabled:
                if self.game == 'Estival Versus':
                    compact_metrics = {'00': (32,38), '01': (64,77), '02': (48,58)}
                    if (self.font['cell_w'], self.font['cell_h']) != compact_metrics.get(self.name):
                        raise FontError('Páginas adicionais no Estival ainda são experimentais e só foram '
                                        'adaptadas para as fontes compactas da localização inglesa (E).')
                elif self.game != 'Burst Re:Newal':
                    raise FontError('Jogo sem suporte a páginas DDS adicionais.')
                cap=nx*ny
                chunk_counts[-1]=cap
                # Use páginas adicionais de 512x512, sem aumentar o tamanho
                # de uma página isolada além das dimensões conhecidas.
                dummy_width=512
                nx2=(dummy_width-ow)//pitch+1
                ny2=(512-ow)//pitch+1
                if nx2*ny2<1:raise FontError('Glifos grandes demais para página adicional.')
                while count>cap:
                    take=min(nx2*ny2,count-cap)
                    chunk_counts.append(take)
                    cap+=take
                if len(chunk_counts)>64:raise FontError('Limite de grupos excedido.')
            layouts.append((current.width,h,ow,pitch,nx))

        # As páginas extras são páginas DDS realmente novas, como ocorre
        # na variante chinesa (9 grupos BIN / 9 DDS no LDS).
        if len(chunk_counts)>groups:
            last_layout=layouts[-1]
            ow,pitch=last_layout[2],last_layout[3]
            nx=(512-ow)//pitch+1
            layouts.extend((512,512,ow,pitch,nx) for _ in range(len(chunk_counts)-groups))
            def supported_rgba_header(pg):
                if pg[:4] != b'DDS ' or len(pg) < 128 or int.from_bytes(pg[16:20],'little') != 512:
                    return False
                if pg[84:88] == b'DX10':
                    return len(pg) >= 148 and int.from_bytes(pg[128:132],'little') in (28,29)
                # Original English Estival uses legacy DDS BGRA8 and/or DXT5;
                # only the existing native BGRA8 headers are safe as templates.
                return (struct.unpack_from('<I', pg, 88)[0] == 32 and
                        struct.unpack_from('<4I', pg, 92) ==
                        (0x00ff0000,0x0000ff00,0x000000ff,0xff000000))
            compatible = [pg for pg in self.sections if supported_rgba_header(pg)]
            # Preserve the game's own DDS header dialect when possible.
            if self.game == 'Estival Versus':
                compatible = [pg for pg in compatible if pg[84:88] != b'DX10']
            else:
                compatible = [pg for pg in compatible if pg[84:88] == b'DX10']
            template = compatible[0] if compatible else None
            if template is None:
                raise FontError('Sem cabeçalho RGBA8/BGRA8 de 512 pixels válido do próprio jogo '
                                'para criar páginas adicionais.')
            from burst_font import rgba_dds
            for _ in range(len(chunk_counts)-groups):
                self.sections.append(rgba_dds(template,Image.new('RGBA',(512,512))))

        fresh=[];new_records=[];new_ranges=[];idx=0
        for g,(count,(W,H,sw,pitch,nx)) in enumerate(zip(chunk_counts,layouts)):
            group_pairs=pairs[idx:idx+count]
            if len(group_pairs)!=count or count<=0:
                raise FontError('Falha de distribuição dos glifos entre páginas.')
            im=Image.new('RGBA',(W,H),(0,0,0,0))
            for j,(_cod,rec,sprite) in enumerate(group_pairs):
                x=(j%nx)*pitch;y=(j//nx)*pitch
                sp=sprite.convert('RGBA')
                if sp.size!=(sw,sw) or y+sw>H:
                    raise FontError(f'Glifo fora dos limites na página {g+1}.')
                im.paste(sp,(x,y))
                # O primeiro campo do registro é o ÍNDICE DO GRUPO DDS.
                # Na V11, este campo não era corrigido ao redistribuir.
                struct.pack_into('<I',rec,0,g)
                struct.pack_into('<4f',rec,28,x/W,(x+sw)/W,y/H,(y+sw)/H)
                new_records.append(rec)
            new_ranges.append((group_pairs[0][0],group_pairs[-1][0],idx,count))
            idx+=count;fresh.append(im)
        if idx!=len(pairs):raise FontError('Não foram alocados todos os glifos.')
        self.font['records']=new_records;self.font['ranges']=new_ranges
        self.font['groups']=len(new_ranges)
        self._index();self._reindex_groups()
        self._estival_images=fresh
        self.image=fresh[-1]
        self._dirty_pages.update(range(len(new_ranges)))
        self.edits.extend(ch for ch,_sprite,_model in entries)

    def save_bytes(self):
        if not self.edits:return self.initial_bin,self.initial_lds
        sections=list(self.sections)
        # Reuse a compatible RGBA8 header rather than trying to encode BC7.
        for g in sorted(self._dirty_pages):
            img=self._estival_page(g)
            old=sections[g]
            if old[84:88] == b'DX10' and int.from_bytes(old[128:132],'little') in (28,29):
                template=old
            elif old[84:88]!=b'DX10' and struct.unpack_from('<I',old,88)[0]==32:
                template=old
            else:
                template=next((pg for pg in sections if
                               ((pg[84:88]==b'DX10' and int.from_bytes(pg[128:132],'little') in (28,29)) or
                                (pg[84:88]!=b'DX10' and struct.unpack_from('<I',pg,88)[0]==32)) and
                                struct.unpack_from('<I',pg,16)[0]==img.width),None)
                if template is None:raise FontError('Sem cabeçalho DDS RGBA8 para reconstruir a página '+str(g+1))
            sections[g]=rgba_dds(template,img)
        from burst_font import write_lds
        return write_bin(self.font),write_lds(sections)

    def commit_game(self, root=None, check_disk=True):
        # root is intentionally not trusted: use the verified font directory.
        return commit_fonts_atomically(self.game, [self])

def load_from_game(root, game, name):
    folder = locate_font_directory(root, game, name)
    b = (folder / f'binary_win_{name}.bin').read_bytes()
    l = (folder / f'fontImage_win_{name}.lds').read_bytes()
    return SenranFont(b, l, name, game, folder)

def commit_fonts_atomically(game, fonts):
    """Validate everything before changes, back up all originals, then write.

    All fonts must belong to the same actual directory and game profile.
    On failure, rollback the files already written; originals remain in backup.
    """
    profile_names(game)
    fonts = list(fonts)
    if not fonts: raise FontError('Nenhuma fonte selecionada.')
    folder = fonts[0].font_directory
    if any(f.game != game or f.name not in PROFILES[game] or f.font_directory != folder for f in fonts):
        raise FontError('Lote contém fontes de jogos ou pastas diferentes; gravação bloqueada.')
    if len(set(f.name for f in fonts)) != len(fonts):
        raise FontError('Lote contém uma fonte duplicada.')

    items = []
    for f in fonts:
        bp = folder / f'binary_win_{f.name}.bin'
        lp = folder / f'fontImage_win_{f.name}.lds'
        if not bp.is_file() or not lp.is_file():raise FontError('Par BIN/LDS ausente: ' + f.name)
        if bp.read_bytes() != f.initial_bin or lp.read_bytes() != f.initial_lds:
            raise FontError('Fonte modificada no disco fora do editor: ' + f.name + '. Reabra antes de salvar.')
        if not f.edits: continue
        nb, nl = f.save_bytes()
        trial = SenranFont(nb, nl, f.name, game, folder)
        original_codes = set(code(rec) for rec in parse_bin(f.initial_bin)['records'])
        if not original_codes.issubset(set(trial.bycode)):
            raise FontError('Códigos originais perdidos na fonte ' + f.name)
        if sorted(trial.bycode) != sorted(f.bycode):
            raise FontError('Reabertura divergiu dos códigos preparados: ' + f.name)
        # Structural and image validation is performed by SenranFont.
        # Ensure newly added pixels survived the LDS/BIN round-trip.
        for ch in set(f.edits):
            if f.get_sprite(ch).tobytes() != trial.get_sprite(ch).tobytes():
                raise FontError('Imagem do glifo não corresponde após reconstrução: ' + repr(ch))
        items.extend([(bp, f.initial_bin, nb), (lp, f.initial_lds, nl)])
    if not items:return None

    label = 'ESTIVAL' if game == 'Estival Versus' else 'BURST'
    backup = folder / ('BACKUP_FONTES_' + label + '_' + datetime.now().strftime('%Y%m%d_%H%M%S'))
    i=2
    while backup.exists():
        backup = folder / ('BACKUP_FONTES_' + label + '_' + datetime.now().strftime('%Y%m%d_%H%M%S') + '_' + str(i))
        i+=1
    backup.mkdir(parents=True)
    try:
        for path, old, _ in items:
            (backup / path.name).write_bytes(old)
            if (backup / path.name).read_bytes() != old:
                raise FontError('Falha ao conferir backup ' + path.name)
    except Exception:
        raise FontError('Não foi possível concluir o backup; nenhum arquivo do jogo foi alterado.')

    written = []
    try:
        for path, old, new in items:
            if path.read_bytes() != old:
                raise FontError('Alteração externa detectada durante salvamento: ' + path.name)
            temp = path.with_name(path.name + '.tmp_senran_v7')
            temp.write_bytes(new)
            if temp.read_bytes() != new:
                raise FontError('Falha de escrita temporária: ' + path.name)
            os.replace(temp, path)
            written.append((path, old))
        for path, old, new in items:
            if path.read_bytes() != new:
                raise FontError('Falha na validação do arquivo salvo: ' + path.name)
    except Exception as exc:
        for path, old in reversed(written):
            path.write_bytes(old)
        for path, old, new in items:
            path.with_name(path.name + '.tmp_senran_v7').unlink(missing_ok=True)
        raise FontError('Salvamento interrompido e arquivos restaurados. Backup mantido em ' + str(backup)) from exc
    for f in fonts:
        for path, old, new in items:
            if path.name == 'binary_win_' + f.name + '.bin':f.initial_bin = new
            if path.name == 'fontImage_win_' + f.name + '.lds':f.initial_lds = new
        f.edits = []
    return backup
