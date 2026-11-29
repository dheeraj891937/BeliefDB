(define (domain blocksworld-crane-c4)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
  (:predicates
    (clear ?x - object)
    (flagged ?x - object)
    (handempty ?x - object)
    (heavy ?x - object)
    (heavy-capable ?x - object)
    (marked ?x - object)
    (on ?x1 ?x2 - object)
    (ontable ?x1 ?x2 - object)
    (sealed ?x1 - object)
    (table-full ?x1 - object)
    (holding ?c - crane ?b - block)
  )

  (:action pickup-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (not (heavy ?b)) (not (sealed ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action pickup-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action putdown-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (ontable ?b ?t) (clear ?b) (table-full ?t))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (marked ?b2)) (not (marked ?b1)))
    :effect (and (handempty ?c) (not (holding ?c ?b1)) (on ?b1 ?b2) (clear ?b1) (not (clear ?b2)))
  )

  (:action unstack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (heavy ?b1)) (not (sealed ?b1)))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (not (on ?b1 ?b2)) (clear ?b2))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (not (on ?b1 ?b2)) (clear ?b2))
  )
)
