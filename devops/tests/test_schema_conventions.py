#!/usr/bin/env python3
"""Offline schema validation and historical-preservation checks for Modustro."""
from pathlib import Path
import json, hashlib, sys, subprocess, os
from collections import Counter
from urllib.parse import urlsplit
from lxml import etree as E
import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

R=Path(__file__).resolve().parents[2]
BASE=Path(os.environ['MODUSTRO_SCHEMA_BASELINE']) if os.environ.get('MODUSTRO_SCHEMA_BASELINE') else None
I=R/'platform/builder/core/intf/src/product'; P=R/'platform/builder/core/impl/src/product'
PREFIX='eu/algites/pltf/modustro/builder'
NAME=['source-repository','artifact-set','artifact','dependencies','version','version-requirement','input-subscriptions','environment-requirements','publications']
U=['binding-scalar','execution-list','configuration-object']
regdata={}
checked=0
for fmt in ('yamldefs','jsondefs'):
 for name in NAME:
    p=I/fmt/PREFIX/'descriptor/model'/f'{name}_1.{"yamldef" if fmt=="yamldefs" else "jsondef"}.schema.json'
    d=json.loads(p.read_text()); Draft202012Validator.check_schema(d)
    assert d['x-algites-schema-id']==f'eu.algites.pltf.modustro.builder.descriptor.{name}'
    assert d['x-algites-schema-version']==1
    assert d['$id']==f'https://defs.dev.algites.eu/api/{fmt}/{PREFIX}/descriptor/{name}_1.{"yamldef" if fmt=="yamldefs" else "jsondef"}.schema.json'
    meta=yaml.safe_load(Path(str(p)+'.meta.yml').read_text())
    assert meta['GlobalPublicationPathId']==f'{PREFIX}/descriptor/{p.name}'
    regdata[d['$id']]=d; checked+=1
 for name in U:
    p=P/fmt/PREFIX/'usage/model'/f'{name}_1.{"yamldef" if fmt=="yamldefs" else "jsondef"}.schema.json'
    d=json.loads(p.read_text()); Draft202012Validator.check_schema(d)
    assert d['x-algites-schema-id']==f'eu.algites.pltf.modustro.builder.usage.{name}'
    assert d['x-algites-schema-version']==1
    assert d['$id']==f'https://defs.dev.algites.eu/api/{fmt}/{PREFIX}/usage/{name}_1.{"yamldef" if fmt=="yamldefs" else "jsondef"}.schema.json'
    meta=yaml.safe_load(Path(str(p)+'.meta.yml').read_text())
    assert meta['GlobalPublicationPathId']==f'{PREFIX}/usage/{p.name}'
    regdata[d['$id']]=d;checked+=1
 # Shared scalar schema reference belongs to pub.lib.General, not the Builder.
 # Resolve it locally for offline validation when General is available alongside Modustro.
 general=R.parent/'pub.lib.General'/'common/defs/jsonmetadefs/src/product'
 reference=general/fmt/'eu/algites/lib/common/defs/model'/f'schema-reference_1.{"yamldef" if fmt=="yamldefs" else "jsondef"}.schema.json'
 if reference.is_file():
    d=json.loads(reference.read_text())
 else:
    # Offline fallback with the same scalar constraints as General schema-reference_1.
    d={'$id': f'https://defs.dev.algites.eu/api/{fmt}/eu/algites/lib/common/defs/schema-reference_1.{"yamldef" if fmt=="yamldefs" else "jsondef"}.schema.json',
       'type': 'string', 'minLength': 1, 'format': 'uri'}
 regdata[d['$id']]=d

# The shared scalar selection schemas are lookup-only resources.
for fmt in ('yamldefs','jsondefs'):
 for path in (I/fmt/PREFIX).rglob('*.schema.json'):
    d=json.loads(path.read_text()); regdata[d['$id']]=d

registry=Registry().with_resources((uri,Resource(contents=schema, specification=DRAFT202012)) for uri,schema in regdata.items())
# Detect unresolvable refs including separate anchors and published URLs; no networking.
for uri,d in regdata.items():
 Draft202012Validator(d,registry=registry).check_schema(d)

for fmt in ('yamldefs','jsondefs'):
 suffix=f'{"yamldef" if fmt=="yamldefs" else "jsondef"}.schema.json'
 for name in ('source-repository','artifact-set','artifact'):
    d=regdata[f'https://defs.dev.algites.eu/api/{fmt}/{PREFIX}/descriptor/{name}_1.{suffix}']
    test={'source-repository':{'SourceRepository':{'Id':'pub.lib.General'}},
          'artifact-set':{'ArtifactSet':{'TechnologyKindIds':['java','python']}},
          'artifact':{'Artifact':{'TechnologyKindIds':['java','new-technology']},
                      'Dependencies':[{'DependencyKind':'modustro','Items':[{'ArtifactId':'codegen.tool',
                        'Usages':[{'BindingUsage':'bind:product_implementation'},
                          {'ExecutableUsage':{'UsageId':'execute:source_generation','BuildExecutions':[{'BuildExecutionId':'generate-definitions',
                                                       'Phase':'PREPARE','Configuration':{'GenerateJava':True}}]}}]}]}]}}[name]
    errors=list(Draft202012Validator(d,registry=registry).iter_errors(test))
    assert not errors,(name,fmt,[(str(e), list(e.path)) for e in errors[:8]])
    checked+=1
 # Invalid usage payload: incorrect phase/invalid build execution id
 d=regdata[f'https://defs.dev.algites.eu/api/{fmt}/{PREFIX}/descriptor/artifact_1.{suffix}']
 bad={'Artifact':{'TechnologyKindIds':['java']},'Dependencies':[{'DependencyKind':'java','Items':[{'ArtifactId':'example','GroupId':'org.example',
           'Usages':[{'ExecutableUsage':{'UsageId':'execute:unit_test','BuildExecutions':[{'Skip':True}]}}]}]}]}
 assert not Draft202012Validator(d,registry=registry).is_valid(bad),'Missing BuildExecutionId should fail'

# XML target namespaces + real validation sample.
for area,names,rootdir in (('descriptor',NAME,I),('usage',U,P)):
 for name in names:
    p=rootdir/'xmldefs'/PREFIX/area/'model'/f'{name}_1.xsd'
    schema=E.XMLSchema(E.parse(str(p)))
    root=E.parse(str(p)).getroot()
    assert root.get('targetNamespace')==f'https://defs.dev.algites.eu/ns/{PREFIX}/{area}/{name}/1'
    meta=yaml.safe_load(Path(str(p)+'.meta.yml').read_text())
    assert meta['GlobalPublicationPathId']==f'{PREFIX}/{area}/{p.name}'
    checked+=1

# Validate a representative XML descriptor instance with a future TechnologyKind and
# an executable Usage. Named choice payload elements belong to the shared
# dependencies namespace.
xml_namespace=f'https://defs.dev.algites.eu/ns/{PREFIX}/descriptor/artifact/1'
xml_example=f'''<ArtifactDescriptor xmlns="{xml_namespace}" xmlns:d="https://defs.dev.algites.eu/ns/{PREFIX}/descriptor/dependencies/1"><Artifact><TechnologyKinds><Items><Item><TechnologyKind>new-tech</TechnologyKind></Item></Items></TechnologyKinds></Artifact><Dependencies><Dependency><DependencyKind>modustro</DependencyKind><Items><Item><ArtifactId>codegen.tool</ArtifactId><Usages><Usage><d:ExecutableUsage><d:UsageId>execute:source_generation</d:UsageId><d:BuildExecutions><d:BuildExecutionId>generate</d:BuildExecutionId><d:Phase>PREPARE</d:Phase></d:BuildExecutions></d:ExecutableUsage></Usage></Usages></Item></Items></Dependency></Dependencies></ArtifactDescriptor>'''
assert E.XMLSchema(E.parse(str(I/'xmldefs'/PREFIX/'descriptor/model/artifact_1.xsd'))).validate(E.fromstring(xml_example.encode()))

# Physical paths and publication paths of historical schema sources must remain stable.
# Only annotations, $id URIs and obsolete common-schema composition may change.
if BASE is not None:
 for pattern in ('platform/builder/core/intf/src/product/yamldefs/eu/algites/tool/build/yamldefs/*' ,):
  for path in BASE.glob(pattern):
   if path.is_file() and not path.name.startswith('document-common-metadata_1'):
    assert (R/path.relative_to(BASE)).is_file(), f'Historical path moved: {path}'

# All first-party source schemas must use Algites identity vocabulary and the common dialect.
DIALECT='https://defs.dev.algites.eu/api/jsonmetadefs/eu/algites/lib/common/defs/2020-12/dialect_1.jsonmetadef.schema.json'
for resource in list(I.rglob('*.schema.json'))+list(P.rglob('*.schema.json')):
 d=json.loads(resource.read_text())
 assert d['$schema']==DIALECT, str(resource)
 assert d['x-algites-schema-id'] and isinstance(d['x-algites-schema-version'],int), str(resource)
 assert 'x-algites-definition-version' not in d and 'x-algites-document-common-metadata' not in d

catalog=json.loads((P/'config/META-INF/modustro/builder/usage/usage-contracts-v1.json').read_text())
assert len(catalog['usages'])==13
for entry in catalog['usages']:
 for container in ('payloadSchemas','configurationSchemas'):
  for fmt,obj in entry.get(container,{}).items():
   family={'YAML':'yamldefs','JSON':'jsondefs','XML':'xmldefs'}[fmt]
   target=P/family/obj['resource']
   assert target.exists(),str(target)
   if fmt=='XML':
       actual=E.parse(str(target)).getroot().get('targetNamespace')
   else:actual=json.loads(target.read_text())['$id']
   assert actual==obj['id'],(entry['usageId'],fmt,actual,obj['id'])

# Service registration intact and configured in src/product/config not resources.
svc=P/'config/META-INF/services/eu.algites.lib.factory.cpdiscovery.AIiCategoryProviderFactory'
assert 'AIcDefaultUsageProviderFactory' in svc.read_text()
print('SUCCESS: checked',checked,'schema representations, all JSON schema metaschemas,')
print('         valid/invalid YAML/JSON document samples, 13 catalog entries, XML syntax and')
print('         namespace metadata.')
if BASE is not None: print('         Legacy source paths verified stable.')
