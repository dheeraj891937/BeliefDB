(define (domain crane-blocksworld-c6)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
  (:predicates
    (clear ?x1 - object)
    (flagged ?x1 - object)
    (handempty ?x1 - object)
    (heavy ?x1 - object)
    (heavy-capable ?x1 - object)
    (marked ?x1 - object)
    (on ?x1 ?x2 - object)
    (ontable ?x1 ?x2 - object)
    (sealed ?x1 - object)
    (table-full ?x1 - object)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (heavy ?b)) (heavy-capable ?c) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)) (holding ?c ?b))
  )

  (:action pick-up-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (heavy ?b) (heavy-capable ?c) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)) (holding ?c ?b))
  )

  (:action put-down
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (not (flagged ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (table-full ?t) (not (holding ?c ?b)))
  )

  (:action stack-light
    :parameters (?c - crane ?b - block ?underblock - block)
    :precondition (and (holding ?c ?b) (clear ?underblock) (not (heavy ?b)) (heavy-capable ?c) (not (sealed ?b)) (not (marked ?underblock)))
    :effect (and (handempty ?c) (clear ?b) (not (clear ?underblock)) (on ?b ?underblock) (not (holding ?c ?b)))
  )

  (:action stack-heavy
    :parameters (?c - crane ?b - block ?underblock - block)
    :precondition (and (holding ?c ?b) (clear ?underblock) (heavy ?b) (heavy-capable ?c) (not (sealed ?b)) (not (marked ?underblock)))
    :effect (and (handempty ?c) (clear ?b) (not (clear ?underblock)) (on ?b ?underblock) (not (holding ?c ?b)))
  )

  (:action unstack-light
    :parameters (?c - crane ?b - block ?underblock - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?underblock) (not (heavy ?b)) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (clear ?underblock) (not (on ?b ?underblock)) (holding ?c ?b))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?underblock - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?underblock) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (clear ?underblock) (not (on ?b ?underblock)) (holding ?c ?b))
  )
)
