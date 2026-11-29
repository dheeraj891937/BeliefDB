(define (domain blocksworld-c2)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?x - block)
    (flagged ?t - table)
    (handempty ?c - crane)
    (heavy ?x - block)
    (heavy-capable ?c - crane)
    (marked ?x - block)
    (on ?x1 - block ?x2 - block)
    (ontable ?x - block ?t - table)
    (sealed ?x - block)
    (table-full ?t - table)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (heavy ?b)) (not (sealed ?b)) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (heavy ?b) (heavy-capable ?c) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-sealed
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (sealed ?b) (heavy-capable ?c) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action put-down
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (not (flagged ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (holding ?c ?b)) (table-full ?t))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (marked ?b2)))
    :effect (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (holding ?c ?b1)) (not (clear ?b2)))
  )

  (:action unstack-light
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (heavy ?b1)) (not (sealed ?b1)))
    :effect (and (not (handempty ?c)) (not (clear ?b1)) (holding ?c ?b1) (clear ?b2) (not (on ?b1 ?b2)))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (heavy ?b1) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b1)) (holding ?c ?b1) (clear ?b2) (not (on ?b1 ?b2)))
  )

  (:action unstack-sealed
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (sealed ?b1) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b1)) (holding ?c ?b1) (clear ?b2) (not (on ?b1 ?b2)))
  )
)
